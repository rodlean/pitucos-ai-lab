from __future__ import annotations

import json
import pytest
from prospector.enrichment.cache import EnrichmentCache
from prospector.enrichment.website_enricher import WebsiteEnricher
from prospector.pipeline import run_pipeline
from prospector.providers.local_file import LocalFileProvider
from prospector.schemas import SearchQuery


@pytest.mark.asyncio
async def test_pipeline_end_to_end_with_local_file_and_no_network(tmp_path) -> None:
    sample_data = [
        {
            "source_id": "1",
            "name": "Pet Shop Exemplo",
            "category": "pet_shop",
            "neighborhood": "Tijuca",
            "city": "Rio de Janeiro",
            "phone": "+55 21 99999-1111",
            "website": None,
        }
    ]
    sample_file = tmp_path / "places.json"
    sample_file.write_text(json.dumps(sample_data), encoding="utf-8")

    cache = EnrichmentCache(db_path=tmp_path / "cache.sqlite3")
    enricher = WebsiteEnricher(cache=cache)
    provider = LocalFileProvider(sample_file)
    query = SearchQuery(city="Rio de Janeiro", neighborhood="Tijuca", category="pet_shop", limit=10)

    json_out = tmp_path / "out.json"
    csv_out = tmp_path / "out.csv"

    queue, summary = await run_pipeline(
        query=query,
        provider=provider,
        provider_name="local_file",
        cache=cache,
        enricher=enricher,
        json_output=json_out,
        csv_output=csv_out,
    )

    assert summary.discovered_count == 1
    assert summary.queue_count == 1
    assert len(queue) == 1
    assert json_out.exists()
    assert csv_out.exists()