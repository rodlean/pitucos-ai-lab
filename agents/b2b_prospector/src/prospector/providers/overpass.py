from __future__ import annotations

import httpx
from prospector.providers.base import PlaceProvider
from prospector.providers.local_file import ProviderError
from prospector.schemas import PlaceCategory, RawPlace, SearchQuery


_CATEGORY_TAGS: dict[PlaceCategory, list[str]] = {
    "pet_shop": ['"shop"="pet"'],
    "veterinary": ['"amenity"="veterinary"'],
    "pet_care": ['"shop"="pet"', '"amenity"="veterinary"'],
    "unknown": ['"shop"="pet"', '"amenity"="veterinary"'],
}


class OverpassProvider(PlaceProvider):
    name = "overpass"

    def __init__(
        self,
        endpoint: str = "https://overpass-api.de/api/interpreter",
        timeout_seconds: float = 20.0,
        user_agent: str = "ai-b2b-prospector/0.1 (contact: local-dev)",
    ) -> None:
        self.endpoint = endpoint
        self.timeout_seconds = timeout_seconds
        self.user_agent = user_agent

    async def search(self, query: SearchQuery) -> list[RawPlace]:
        ql = self._build_query(query)
        headers = {"User-Agent": self.user_agent}

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds, headers=headers) as client:
                response = await client.post(self.endpoint, data={"data": ql})
                response.raise_for_status()
                payload = response.json()
        except httpx.TimeoutException as exc:
            raise ProviderError(f"Timeout ao consultar Overpass API ({self.timeout_seconds}s).") from exc
        except httpx.HTTPStatusError as exc:
            raise ProviderError(
                f"Erro HTTP {exc.response.status_code} ao consultar Overpass API."
            ) from exc
        except (httpx.RequestError, ValueError) as exc:
            raise ProviderError(f"Falha de rede/resposta na Overpass API: {exc}") from exc

        elements = payload.get("elements", [])
        places: list[RawPlace] = []

        for el in elements:
            tags = el.get("tags") or {}
            name = tags.get("name")
            if not name:
                continue

            lat = el.get("lat") or (el.get("center") or {}).get("lat")
            lon = el.get("lon") or (el.get("center") or {}).get("lon")
            street = tags.get("addr:street")
            housenumber = tags.get("addr:housenumber")
            address = f"{street}, {housenumber}" if street and housenumber else street

            places.append(
                RawPlace(
                    source=self.name,
                    source_id=f"{el.get('type', 'node')}/{el.get('id', '')}",
                    name=name,
                    category=self._infer_category(tags),
                    address=address,
                    neighborhood=tags.get("addr:suburb") or tags.get("addr:neighbourhood") or query.neighborhood,
                    city=tags.get("addr:city") or query.city,
                    phone=tags.get("phone") or tags.get("contact:phone"),
                    website=tags.get("website") or tags.get("contact:website"),
                    latitude=lat,
                    longitude=lon,
                )
            )
            if len(places) >= query.limit:
                break

        return places

    @staticmethod
    def _build_query(query: SearchQuery) -> str:
        area_name = f"{query.neighborhood}, {query.city}" if query.neighborhood else query.city
        tag_filters = _CATEGORY_TAGS.get(query.category, _CATEGORY_TAGS["pet_shop"])
        clauses = []
        for tf in tag_filters:
            clauses.append(f'  nwr[{tf}](area.searchArea);')
        joined = "\n".join(clauses)
        return (
            f'[out:json][timeout:25];\n'
            f'area["name"~"{area_name}",i]->.searchArea;\n'
            f'(\n{joined}\n);\n'
            f'out center {query.limit};'
        )

    @staticmethod
    def _infer_category(tags: dict) -> PlaceCategory:
        if tags.get("amenity") == "veterinary":
            return "veterinary"
        if tags.get("shop") == "pet":
            return "pet_shop"
        return "unknown"