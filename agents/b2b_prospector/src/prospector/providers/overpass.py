from __future__ import annotations

import asyncio
import random
from typing import Any
import httpx
from prospector.providers.base import PlaceProvider
from prospector.providers.local_file import ProviderError
from prospector.schemas import PlaceCategory, RawPlace, SearchQuery


DEFAULT_OVERPASS_ENDPOINTS: tuple[str, ...] = (
    "https://overpass-api.de/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
)


class OverpassProvider(PlaceProvider):
    """Provedor de descoberta via Overpass API (OpenStreetMap) com retry e fallback de endpoints."""

    name = "overpass"

    def __init__(
        self,
        endpoints: list[str] | tuple[str, ...] | None = None,
        timeout_seconds: float = 20.0,
        max_retries_per_endpoint: int = 2,
        base_backoff_seconds: float = 0.5,
        user_agent: str = "ai-b2b-prospector/0.2 (+local-discovery)",
    ) -> None:
        chosen = list(endpoints) if endpoints else list(DEFAULT_OVERPASS_ENDPOINTS)
        if not chosen:
            raise ValueError("É necessário informar ao menos um endpoint da Overpass API.")
        self.endpoints = chosen
        self.timeout_seconds = timeout_seconds
        self.max_retries_per_endpoint = max(1, max_retries_per_endpoint)
        self.base_backoff_seconds = base_backoff_seconds
        self.user_agent = user_agent

    async def search(self, query: SearchQuery) -> list[RawPlace]:
        overpass_ql = self._build_query(query)
        last_error: str | None = None

        async with httpx.AsyncClient(
            timeout=self.timeout_seconds,
            headers={"User-Agent": self.user_agent},
        ) as client:
            for endpoint in self.endpoints:
                for attempt in range(1, self.max_retries_per_endpoint + 1):
                    try:
                        response = await client.post(endpoint, data={"data": overpass_ql})
                        if response.status_code == 429 or response.status_code >= 500:
                            raise httpx.HTTPStatusError(
                                f"Erro HTTP {response.status_code} ao consultar Overpass API ({endpoint}).",
                                request=response.request,
                                response=response,
                            )
                        response.raise_for_status()
                        payload: dict[str, Any] = response.json()
                        elements = payload.get("elements", [])
                        places = [
                            self._element_to_raw_place(elem, default_category=query.category)
                            for elem in elements
                            if isinstance(elem, dict)
                        ]
                        return places[: query.limit]
                    except httpx.TimeoutException as exc:
                        last_error = f"Timeout ao consultar Overpass API em {endpoint}."
                        if attempt < self.max_retries_per_endpoint:
                            await asyncio.sleep(self._compute_backoff(attempt))
                        else:
                            break
                    except httpx.HTTPStatusError as exc:
                        status = exc.response.status_code if exc.response is not None else "desconhecido"
                        last_error = f"Erro HTTP {status} ao consultar Overpass API em {endpoint}."
                        is_transient = status == 429 or (isinstance(status, int) and status >= 500)
                        if is_transient and attempt < self.max_retries_per_endpoint:
                            await asyncio.sleep(self._compute_backoff(attempt))
                        else:
                            break
                    except httpx.RequestError as exc:
                        last_error = f"Falha de rede ao consultar Overpass API em {endpoint}: {exc}"
                        if attempt < self.max_retries_per_endpoint:
                            await asyncio.sleep(self._compute_backoff(attempt))
                        else:
                            break
                    except ValueError as exc:
                        raise ProviderError("Resposta JSON inválida da Overpass API.") from exc

        raise ProviderError(last_error or "Falha ao consultar todos os endpoints da Overpass API.")

    def _compute_backoff(self, attempt: int) -> float:
        exponential = self.base_backoff_seconds * (2 ** (attempt - 1))
        jitter = random.uniform(0.0, self.base_backoff_seconds)
        return exponential + jitter

    def _build_query(self, query: SearchQuery) -> str:
        area_filters = [f'["name"~"{self._escape_regex(query.city)}",i]']
        if query.neighborhood:
            area_filters.append(f'["name"~"{self._escape_regex(query.neighborhood)}",i]')
        area_filter_str = "".join(area_filters)

        shop_filter = '["shop"~"pet|宠物|pet_grooming",i]'
        if query.category == "veterinary":
            shop_filter = '["amenity"="veterinary"]'
        elif query.category == "pet_care":
            shop_filter = '["shop"~"pet|pet_grooming",i]'

        return f"""
        [out:json][timeout:15];
        area{area_filter_str}->.searchArea;
        (
          node{shop_filter}(area.searchArea);
          way{shop_filter}(area.searchArea);
        );
        out center tags {query.limit};
        """.strip()

    @staticmethod
    def _escape_regex(value: str) -> str:
        for ch in ('\\', '"', '.', '^', '$', '*', '+', '?', '(', ')', '[', ']', '{', '}', '|'):
            value = value.replace(ch, f"\\{ch}")
        return value

    def _element_to_raw_place(self, elem: dict[str, Any], default_category: PlaceCategory) -> RawPlace:
        tags = elem.get("tags") or {}
        if not isinstance(tags, dict):
            tags = {}

        name = tags.get("name") or tags.get("brand") or f"OSM {elem.get('type', 'elem')} {elem.get('id', '')}".strip()

        lat = elem.get("lat")
        lon = elem.get("lon")
        center = elem.get("center")
        if (lat is None or lon is None) and isinstance(center, dict):
            lat = center.get("lat")
            lon = center.get("lon")

        street = tags.get("addr:street")
        housenumber = tags.get("addr:housenumber")
        address = f"{street}, {housenumber}" if street and housenumber else (street or tags.get("addr:full"))

        category: PlaceCategory = default_category
        if tags.get("amenity") == "veterinary":
            category = "veterinary"
        elif tags.get("shop") == "pet":
            category = "pet_shop"

        return RawPlace(
            source=self.name,
            source_id=f"{elem.get('type', 'element')}/{elem.get('id', '0')}",
            name=str(name),
            category=category,
            address=address,
            neighborhood=tags.get("addr:suburb") or tags.get("addr:neighbourhood"),
            city=tags.get("addr:city"),
            phone=tags.get("phone") or tags.get("contact:phone"),
            website=tags.get("website") or tags.get("contact:website"),
            latitude=float(lat) if lat is not None else None,
            longitude=float(lon) if lon is not None else None,
        )