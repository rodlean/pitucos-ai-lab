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

# (south, west, north, east)
NEIGHBORHOOD_BBOX_FALLBACKS: dict[tuple[str, str], tuple[float, float, float, float]] = {
    ("rio de janeiro", "tijuca"): (-22.955, -43.275, -22.905, -43.215),
}

CITY_BBOX_FALLBACKS: dict[str, tuple[float, float, float, float]] = {
    "rio de janeiro": (-23.08, -43.80, -22.74, -43.10),
}


class OverpassProvider(PlaceProvider):
    """Provedor de descoberta via Overpass API com detecção de HTML/XHTML, prioridade de bbox e fallback."""

    name = "overpass"

    def __init__(
        self,
        endpoints: list[str] | tuple[str, ...] | None = None,
        timeout_seconds: float = 25.0,
        max_retries_per_endpoint: int = 2,
        base_backoff_seconds: float = 0.5,
        user_agent: str = "ai-b2b-prospector/0.4 (+pitucos-natural-local-discovery)",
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
        queries_to_try = self._build_queries_in_priority_order(query)
        last_error: str | None = None

        async with httpx.AsyncClient(
            timeout=self.timeout_seconds,
            headers={"User-Agent": self.user_agent},
        ) as client:
            for ql in queries_to_try:
                for endpoint in self.endpoints:
                    for attempt in range(1, self.max_retries_per_endpoint + 1):
                        try:
                            response = await client.post(endpoint, data={"data": ql})
                            if response.status_code == 429 or response.status_code >= 500:
                                raise httpx.HTTPStatusError(
                                    f"Erro HTTP {response.status_code} ao consultar Overpass API ({endpoint}).",
                                    request=response.request,
                                    response=response,
                                )
                            response.raise_for_status()

                            if self._is_html_or_xml_response(response):
                                preview = response.text[:140].replace("\n", " ").strip()
                                raise ValueError(f"Resposta HTML/XHTML inesperada de {endpoint}: {preview!r}")

                            payload: dict[str, Any] = response.json()
                            elements = payload.get("elements", [])
                            places = [
                                self._element_to_raw_place(elem, default_category=query.category)
                                for elem in elements
                                if isinstance(elem, dict)
                            ]
                            if places:
                                return places[: query.limit]
                            break
                        except httpx.TimeoutException:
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
                            last_error = str(exc) or f"Resposta inválida de {endpoint}."
                            if attempt < self.max_retries_per_endpoint:
                                await asyncio.sleep(self._compute_backoff(attempt))
                            else:
                                break

        if last_error:
            raise ProviderError(last_error)
        return []

    @staticmethod
    def _is_html_or_xml_response(response: httpx.Response) -> bool:
        ctype = (response.headers.get("content-type") or "").lower()
        if any(token in ctype for token in ("text/html", "application/xhtml+xml", "text/xml")):
            return True
        snippet = response.text.lstrip()[:64].lower()
        return snippet.startswith(("<!doctype html", "<html", "<?xml"))

    def _build_queries_in_priority_order(self, query: SearchQuery) -> list[str]:
        ordered: list[str] = []
        bbox = self._resolve_bbox(query)
        area_ql = self._build_area_query(query)
        bbox_ql = self._build_bbox_query(query, bbox) if bbox else None

        if bbox_ql:
            ordered.append(bbox_ql)
            ordered.append(area_ql)
        else:
            ordered.append(area_ql)
        return ordered

    def _resolve_bbox(self, query: SearchQuery) -> tuple[float, float, float, float] | None:
        city_key = query.city.strip().lower()
        if query.neighborhood:
            nb_key = (city_key, query.neighborhood.strip().lower())
            if nb_key in NEIGHBORHOOD_BBOX_FALLBACKS:
                return NEIGHBORHOOD_BBOX_FALLBACKS[nb_key]
        return CITY_BBOX_FALLBACKS.get(city_key)

    def _compute_backoff(self, attempt: int) -> float:
        exponential = self.base_backoff_seconds * (2 ** (attempt - 1))
        jitter = random.uniform(0.0, self.base_backoff_seconds)
        return exponential + jitter

    def _shop_filter(self, query: SearchQuery) -> str:
        if query.category == "veterinary":
            return '["amenity"="veterinary"]'
        return '["shop"~"pet|pet_grooming",i]'

    def _build_area_query(self, query: SearchQuery) -> str:
        target_name = query.neighborhood or query.city
        area_name = self._escape_regex(target_name)
        shop_filter = self._shop_filter(query)

        return f"""[out:json][timeout:15];
area["name"~"^{area_name}$",i]->.searchArea;
(
  node{shop_filter}(area.searchArea);
  way{shop_filter}(area.searchArea);
);
out center tags {query.limit};"""

    def _build_bbox_query(
        self,
        query: SearchQuery,
        bbox: tuple[float, float, float, float],
    ) -> str:
        south, west, north, east = bbox
        shop_filter = self._shop_filter(query)
        return f"""[out:json][timeout:15];
(
  node{shop_filter}({south},{west},{north},{east});
  way{shop_filter}({south},{west},{north},{east});
);
out center tags {query.limit};"""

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