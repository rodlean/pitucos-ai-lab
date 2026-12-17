from __future__ import annotations

import httpx
import pytest
from prospector.providers.local_file import ProviderError
from prospector.providers.overpass import OverpassProvider
from prospector.schemas import SearchQuery


@pytest.mark.asyncio
async def test_overpass_provider_parses_elements_and_normalizes(monkeypatch) -> None:
    sample_payload = {
        "elements": [
            {
                "type": "node",
                "id": 101,
                "lat": -22.924,
                "lon": -43.233,
                "tags": {
                    "name": "Pet Tijuca",
                    "shop": "pet",
                    "addr:street": "Rua Conde de Bonfim",
                    "addr:housenumber": "500",
                    "website": "pettijuca.example.com",
                },
            },
            {
                "type": "way",
                "id": 202,
                "center": {"lat": -22.928, "lon": -43.237},
                "tags": {
                    "name": "Clínica Vet Tijuca",
                    "amenity": "veterinary",
                    "phone": "+55 21 98888-0000",
                },
            },
            {
                "type": "node",
                "id": 303,
                "tags": {"shop": "pet"},  # sem 'name': deve ser ignorado
            },
        ]
    }

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> "FakeAsyncClient":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> None:
            return None

        async def post(self, url: str, data: dict | None = None) -> httpx.Response:
            request = httpx.Request("POST", url)
            return httpx.Response(200, json=sample_payload, request=request)

    monkeypatch.setattr(httpx, "AsyncClient", FakeAsyncClient)

    provider = OverpassProvider()
    query = SearchQuery(city="Rio de Janeiro", neighborhood="Tijuca", category="pet_care", limit=10)
    results = await provider.search(query)

    assert len(results) == 2
    assert results[0].source == "overpass"
    assert results[0].source_id == "node/101"
    assert results[0].category == "pet_shop"
    assert results[0].website == "https://pettijuca.example.com"
    assert results[0].address == "Rua Conde de Bonfim, 500"

    assert results[1].source_id == "way/202"
    assert results[1].category == "veterinary"
    assert results[1].latitude == -22.928
    assert results[1].longitude == -43.237


@pytest.mark.asyncio
async def test_overpass_provider_raises_provider_error_on_timeout(monkeypatch) -> None:
    class TimeoutAsyncClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> "TimeoutAsyncClient":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> None:
            return None

        async def post(self, url: str, data: dict | None = None) -> httpx.Response:
            raise httpx.TimeoutException("timed out")

    monkeypatch.setattr(httpx, "AsyncClient", TimeoutAsyncClient)

    provider = OverpassProvider(timeout_seconds=1.0)
    with pytest.raises(ProviderError):
        await provider.search(SearchQuery(city="Rio de Janeiro"))