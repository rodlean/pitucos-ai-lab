from __future__ import annotations

import httpx
import pytest
from prospector.providers.local_file import ProviderError
from prospector.providers.nominatim import NominatimProvider
from prospector.schemas import SearchQuery


@pytest.mark.asyncio
async def test_nominatim_provider_parses_results_and_normalizes(monkeypatch) -> None:
    sample_payload = [
        {
            "place_id": 98765,
            "osm_type": "node",
            "osm_id": 54321,
            "lat": "-22.9245",
            "lon": "-43.2331",
            "name": "Pet Natural Tijuca",
            "display_name": "Pet Natural Tijuca, Rua Conde de Bonfim, Tijuca, Rio de Janeiro, Brasil",
            "address": {
                "road": "Rua Conde de Bonfim",
                "house_number": "410",
                "suburb": "Tijuca",
                "city": "Rio de Janeiro",
            },
        }
    ]

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> "FakeClient":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> None:
            return None

        async def get(self, url: str, params: dict | None = None) -> httpx.Response:
            req = httpx.Request("GET", url)
            return httpx.Response(200, json=sample_payload, request=req)

    monkeypatch.setattr(httpx, "AsyncClient", FakeClient)

    provider = NominatimProvider(endpoints=["https://nominatim.example/search"])
    query = SearchQuery(city="Rio de Janeiro", neighborhood="Tijuca", category="pet_shop", limit=10)
    places = await provider.search(query)

    assert len(places) == 1
    assert places[0].source == "nominatim"
    assert places[0].source_id == "node/54321"
    assert places[0].name == "Pet Natural Tijuca"
    assert places[0].address == "Rua Conde de Bonfim, 410"
    assert places[0].neighborhood == "Tijuca"
    assert places[0].city == "Rio de Janeiro"


@pytest.mark.asyncio
async def test_nominatim_provider_retries_429_and_succeeds(monkeypatch) -> None:
    attempts = 0
    sample_payload = [
        {
            "osm_type": "way",
            "osm_id": 111,
            "lat": "-22.92",
            "lon": "-43.23",
            "name": "Clínica Pet Tijuca",
            "address": {"suburb": "Tijuca", "city": "Rio de Janeiro"},
        }
    ]

    class RetryClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> "RetryClient":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> None:
            return None

        async def get(self, url: str, params: dict | None = None) -> httpx.Response:
            nonlocal attempts
            attempts += 1
            req = httpx.Request("GET", url)
            if attempts == 1:
                return httpx.Response(429, text="Too Many Requests", request=req)
            return httpx.Response(200, json=sample_payload, request=req)

    monkeypatch.setattr(httpx, "AsyncClient", RetryClient)

    provider = NominatimProvider(
        endpoints=["https://nominatim.example/search"],
        max_retries_per_endpoint=2,
        base_backoff_seconds=0.01,
    )
    query = SearchQuery(city="Rio de Janeiro", neighborhood="Tijuca", category="veterinary", limit=5)
    places = await provider.search(query)

    assert attempts == 2
    assert len(places) == 1
    assert places[0].name == "Clínica Pet Tijuca"


@pytest.mark.asyncio
async def test_nominatim_provider_raises_provider_error_on_timeout(monkeypatch) -> None:
    class TimeoutClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> "TimeoutClient":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> None:
            return None

        async def get(self, url: str, params: dict | None = None) -> httpx.Response:
            raise httpx.ReadTimeout("timed out")

    monkeypatch.setattr(httpx, "AsyncClient", TimeoutClient)

    provider = NominatimProvider(
        endpoints=["https://nominatim.example/search"],
        max_retries_per_endpoint=1,
        base_backoff_seconds=0.01,
    )
    query = SearchQuery(city="Rio de Janeiro", category="pet_shop", limit=5)

    with pytest.raises(ProviderError):
        await provider.search(query)