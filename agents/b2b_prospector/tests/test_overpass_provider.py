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
                "id": 12345,
                "lat": -22.925,
                "lon": -43.235,
                "tags": {
                    "name": "Pet Shop Tijuca",
                    "shop": "pet",
                    "addr:street": "Rua Conde de Bonfim",
                    "addr:housenumber": "500",
                    "addr:suburb": "Tijuca",
                    "addr:city": "Rio de Janeiro",
                    "phone": "+55 21 2222-3333",
                    "website": "petshoptijuca.com.br",
                },
            }
        ]
    }

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> "FakeClient":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> None:
            return None

        async def post(self, url: str, data: dict | None = None) -> httpx.Response:
            req = httpx.Request("POST", url)
            return httpx.Response(200, json=sample_payload, request=req)

    monkeypatch.setattr(httpx, "AsyncClient", FakeClient)

    provider = OverpassProvider(endpoints=["https://primary.example/api"])
    query = SearchQuery(city="Rio de Janeiro", neighborhood="Tijuca", category="pet_shop", limit=10)
    places = await provider.search(query)

    assert len(places) == 1
    assert places[0].source == "overpass"
    assert places[0].source_id == "node/12345"
    assert places[0].name == "Pet Shop Tijuca"
    assert places[0].website == "https://petshoptijuca.com.br"
    assert places[0].address == "Rua Conde de Bonfim, 500"


@pytest.mark.asyncio
async def test_overpass_provider_raises_provider_error_on_timeout(monkeypatch) -> None:
    class TimeoutClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> "TimeoutClient":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> None:
            return None

        async def post(self, url: str, data: dict | None = None) -> httpx.Response:
            raise httpx.ReadTimeout("timed out")

    monkeypatch.setattr(httpx, "AsyncClient", TimeoutClient)

    provider = OverpassProvider(
        endpoints=["https://primary.example/api"],
        max_retries_per_endpoint=1,
        base_backoff_seconds=0.01,
    )
    query = SearchQuery(city="Rio de Janeiro", category="pet_shop", limit=5)

    with pytest.raises(ProviderError):
        await provider.search(query)


@pytest.mark.asyncio
async def test_overpass_provider_falls_back_on_502_bad_gateway(monkeypatch) -> None:
    calls: list[str] = []
    success_payload = {
        "elements": [
            {
                "type": "node",
                "id": 777,
                "lat": -22.92,
                "lon": -43.23,
                "tags": {"name": "Fallback Pet", "shop": "pet"},
            }
        ]
    }

    class FallbackClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> "FallbackClient":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> None:
            return None

        async def post(self, url: str, data: dict | None = None) -> httpx.Response:
            calls.append(url)
            req = httpx.Request("POST", url)
            if "bad.example" in url:
                return httpx.Response(502, text="Bad Gateway", request=req)
            return httpx.Response(200, json=success_payload, request=req)

    monkeypatch.setattr(httpx, "AsyncClient", FallbackClient)

    provider = OverpassProvider(
        endpoints=["https://bad.example/api", "https://good.example/api"],
        max_retries_per_endpoint=1,
        base_backoff_seconds=0.01,
    )
    query = SearchQuery(city="Rio de Janeiro", neighborhood="Tijuca", category="pet_shop", limit=5)
    places = await provider.search(query)

    assert len(places) == 1
    assert places[0].name == "Fallback Pet"
    assert "https://bad.example/api" in calls
    assert "https://good.example/api" in calls


@pytest.mark.asyncio
async def test_overpass_provider_detects_xhtml_immediately_and_prioritizes_bbox(monkeypatch) -> None:
    queries_sent: list[str] = []
    success_payload = {
        "elements": [
            {
                "type": "node",
                "id": 909,
                "lat": -22.924,
                "lon": -43.233,
                "tags": {"name": "BBox Pet Tijuca", "shop": "pet"},
            }
        ]
    }

    class XhtmlThenBBoxClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> "XhtmlThenBBoxClient":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> None:
            return None

        async def post(self, url: str, data: dict | None = None) -> httpx.Response:
            ql = (data or {}).get("data", "")
            queries_sent.append(ql)
            req = httpx.Request("POST", url)
            if "xhtml.example" in url:
                return httpx.Response(
                    200,
                    text='<?xml version="1.0" encoding="UTF-8"?><html><body>Busy</body></html>',
                    headers={"content-type": "text/html; charset=utf-8"},
                    request=req,
                )
            return httpx.Response(200, json=success_payload, request=req)

    monkeypatch.setattr(httpx, "AsyncClient", XhtmlThenBBoxClient)

    provider = OverpassProvider(
        endpoints=["https://xhtml.example/api", "https://json.example/api"],
        max_retries_per_endpoint=1,
        base_backoff_seconds=0.01,
    )
    query = SearchQuery(city="Rio de Janeiro", neighborhood="Tijuca", category="pet_shop", limit=5)
    places = await provider.search(query)

    assert len(places) == 1
    assert places[0].name == "BBox Pet Tijuca"
    # A primeira query enviada deve ser o bbox mapeado da Tijuca (-22.955,-43.275,-22.905,-43.215)
    assert "-22.955,-43.275,-22.905,-43.215" in queries_sent[0]