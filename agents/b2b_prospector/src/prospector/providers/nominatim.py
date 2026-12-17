from __future__ import annotations

import asyncio
import random
from typing import Any
import httpx
from prospector.providers.base import PlaceProvider
from prospector.providers.local_file import ProviderError
from prospector.schemas import PlaceCategory, RawPlace, SearchQuery


DEFAULT_NOMINATIM_ENDPOINTS: tuple[str, ...] = (
    "https://nominatim.openstreetmap.org/search",
)


class NominatimProvider(PlaceProvider):
    """Provedor alternativo gratuito via Nominatim (OpenStreetMap) com retry e backoff."""

    name = "nominatim"

    def __init__(
        self,
        endpoints: list[str] | tuple[str, ...] | None = None,
        timeout_seconds: float = 20.0,
        max_retries_per_endpoint: int = 2,
        base_backoff_seconds: float = 1.0,
        user_agent: str = "ai-b2b-prospector/0.4 (+pitucos-natural-local-discovery)",
    ) -> None:
        chosen = list(endpoints) if endpoints else list(DEFAULT_NOMINATIM_ENDPOINTS)
        if not chosen:
            raise ValueError("É necessário informar ao menos um endpoint do Nominatim.")
        self.endpoints = chosen
        self.timeout_seconds = timeout_seconds
        self.max_retries_per_endpoint = max(1, max_retries_per_endpoint)
        self.base_backoff_seconds = base_backoff_seconds
        self.user_agent = user_agent

    async def search(self, query: SearchQuery) -> list[RawPlace]:
        params = self._build_params(query)
        last_error: str | None = None

        async with httpx.AsyncClient(
            timeout=self.timeout_seconds,
            headers={
                "User-Agent": self.user_agent,
                "Accept": "application/json",
            },
        ) as client:
            for endpoint in self.endpoints:
                for attempt in range(1, self.max_retries_per_endpoint + 1):
                    try:
                        response = await client.get(endpoint, params=params)
                        if response.status_code == 429 or response.status_code >= 500:
                            raise httpx.HTTPStatusError(
                                f"Erro HTTP {response.status_code} ao consultar Nominatim ({endpoint}).",
                                request=response.request,
                                response=response,
                            )
                        response.raise_for_status()

                        if self._is_html_or_xml_response(response):
                            preview = response.text[:140].replace("\n", " ").strip()
                            raise ValueError(f"Resposta HTML/XHTML inesperada do Nominatim ({endpoint}): {preview!r}")

                        payload: Any = response.json()
                        if not isinstance(payload, list):
                            raise ValueError("Resposta JSON do Nominatim não é uma lista de resultados.")

                        places = [
                            self._item_to_raw_place(item, default_category=query.category)
                            for item in payload
                            if isinstance(item, dict)
                        ]
                        return places[: query.limit]
                    except httpx.TimeoutException:
                        last_error = f"Timeout ao consultar Nominatim em {endpoint}."
                        if attempt < self.max_retries_per_endpoint:
                            await asyncio.sleep(self._compute_backoff(attempt))
                        else:
                            break
                    except httpx.HTTPStatusError as exc:
                        status = exc.response.status_code if exc.response is not None else "desconhecido"
                        last_error = f"Erro HTTP {status} ao consultar Nominatim em {endpoint}."
                        is_transient = status == 429 or (isinstance(status, int) and status >= 500)
                        if is_transient and attempt < self.max_retries_per_endpoint:
                            await asyncio.sleep(self._compute_backoff(attempt))
                        else:
                            break
                    except httpx.RequestError as exc:
                        last_error = f"Falha de rede ao consultar Nominatim em {endpoint}: {exc}"
                        if attempt < self.max_retries_per_endpoint:
                            await asyncio.sleep(self._compute_backoff(attempt))
                        else:
                            break
                    except ValueError as exc:
                        last_error = str(exc) or f"Resposta inválida do Nominatim em {endpoint}."
                        if attempt < self.max_retries_per_endpoint:
                            await asyncio.sleep(self._compute_backoff(attempt))
                        else:
                            break

        raise ProviderError(last_error or "Falha ao consultar todos os endpoints do Nominatim.")

    def _compute_backoff(self, attempt: int) -> float:
        exponential = self.base_backoff_seconds * (2 ** (attempt - 1))
        jitter = random.uniform(0.0, self.base_backoff_seconds)
        return exponential + jitter

    @staticmethod
    def _is_html_or_xml_response(response: httpx.Response) -> bool:
        ctype = (response.headers.get("content-type") or "").lower()
        if any(token in ctype for token in ("text/html", "application/xhtml+xml", "text/xml")):
            return True
        snippet = response.text.lstrip()[:64].lower()
        return snippet.startswith(("<!doctype html", "<html", "<?xml"))

    def _build_params(self, query: SearchQuery) -> dict[str, str | int]:
        category_terms = {
            "pet_shop": "pet shop",
            "veterinary": "clinica veterinaria",
            "pet_care": "banho e tosa pet",
        }
        term = category_terms.get(query.category, query.category.replace("_", " "))
        location_parts = [part for part in (query.neighborhood, query.city, "Brasil") if part]
        search_text = f"{term}, {', '.join(location_parts)}"
        capped_limit = max(1, min(query.limit, 50))

        return {
            "q": search_text,
            "format": "json",
            "addressdetails": 1,
            "limit": capped_limit,
        }

    def _item_to_raw_place(self, item: dict[str, Any], default_category: PlaceCategory) -> RawPlace:
        address_details = item.get("address") or {}
        if not isinstance(address_details, dict):
            address_details = {}

        raw_name = item.get("name")
        if not raw_name:
            display_name = str(item.get("display_name") or "").strip()
            raw_name = display_name.split(",")[0].strip() if display_name else f"OSM {item.get('osm_id', '0')}"

        road = address_details.get("road")
        house_number = address_details.get("house_number")
        address = f"{road}, {house_number}" if road and house_number else (road or item.get("display_name"))

        neighborhood = (
            address_details.get("suburb")
            or address_details.get("neighbourhood")
            or address_details.get("city_district")
        )
        city = (
            address_details.get("city")
            or address_details.get("town")
            or address_details.get("municipality")
        )

        osm_type = str(item.get("osm_type") or "place").lower()
        osm_id = str(item.get("osm_id") or item.get("place_id") or "0")

        lat = item.get("lat")
        lon = item.get("lon")

        return RawPlace(
            source=self.name,
            source_id=f"{osm_type}/{osm_id}",
            name=str(raw_name),
            category=default_category,
            address=str(address) if address else None,
            neighborhood=str(neighborhood) if neighborhood else None,
            city=str(city) if city else None,
            phone=None,
            website=None,
            latitude=float(lat) if lat is not None else None,
            longitude=float(lon) if lon is not None else None,
        )