from __future__ import annotations

import httpx
import pytest
from prospector.enrichment.cache import EnrichmentCache
from prospector.enrichment.website_enricher import WebsiteEnricher
from prospector.schemas import RawPlace


@pytest.mark.asyncio
async def test_enricher_extracts_signals_and_uses_cache(monkeypatch, tmp_path) -> None:
    calls = {"count": 0}

    html = """
    <html>
      <head>
        <title>Cantinho do Cão - Pet Shop Natural</title>
        <meta name="description" content="Petiscos naturais e banho e tosa na Tijuca.">
      </head>
      <body>
        <h1>Petiscos naturais e banho e tosa</h1>
        <p>Atendimento em Tijuca. Contato: contato@cantinhodocao.com.br</p>
      </body>
    </html>
    """

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> "FakeClient":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> None:
            return None

        async def get(self, url: str) -> httpx.Response:
            calls["count"] += 1
            req = httpx.Request("GET", url)
            return httpx.Response(200, text=html, request=req)

    monkeypatch.setattr(httpx, "AsyncClient", FakeClient)

    cache = EnrichmentCache(db_path=tmp_path / "cache.sqlite3")
    enricher = WebsiteEnricher(cache=cache, max_concurrency=2)

    place = RawPlace(
        source="local_file",
        source_id="1",
        name="Cantinho do Cão",
        website="cantinhodocao.com.br",
    )

    first = await enricher.enrich_one(place)
    assert first.status == "enriched"
    assert first.attempts == 1
    assert first.website_data is not None
    assert "natural_food" in first.website_data.detected_signals
    assert "grooming_care" in first.website_data.detected_signals
    assert "contato@cantinhodocao.com.br" in first.website_data.found_emails
    assert calls["count"] == 1

    second = await enricher.enrich_one(place)
    assert second.status == "cached"
    assert second.attempts == 0
    assert calls["count"] == 1


@pytest.mark.asyncio
async def test_enricher_retries_transient_503_and_succeeds(monkeypatch) -> None:
    attempts_seen = {"n": 0}

    class FlakyClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> "FlakyClient":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> None:
            return None

        async def get(self, url: str) -> httpx.Response:
            attempts_seen["n"] += 1
            req = httpx.Request("GET", url)
            if attempts_seen["n"] == 1:
                return httpx.Response(503, text="Service Unavailable", request=req)
            return httpx.Response(200, text="<html><title>Pet OK</title><body>Loja pet</body></html>", request=req)

    monkeypatch.setattr(httpx, "AsyncClient", FlakyClient)

    enricher = WebsiteEnricher(max_retries=3, base_backoff_seconds=0.01)
    place = RawPlace(source="overpass", source_id="node/1", name="Pet OK", website="https://petok.example.com")

    lead = await enricher.enrich_one(place)
    assert lead.status == "enriched"
    assert lead.attempts == 2
    assert attempts_seen["n"] == 2