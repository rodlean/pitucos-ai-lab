from __future__ import annotations

from pathlib import Path
import pytest

from prospector.pipeline import run_pipeline
from prospector.providers.base import PlaceProvider
from prospector.providers.local_file import ProviderError
from prospector.schemas import RawPlace, SearchQuery


class _FailingOverpassProvider(PlaceProvider):
    name = "overpass"

    async def search(self, query: SearchQuery) -> list[RawPlace]:
        raise ProviderError("Overpass indisponível no teste")


class _HealthyNominatimProvider(PlaceProvider):
    name = "nominatim"

    async def search(self, query: SearchQuery) -> list[RawPlace]:
        return [
            RawPlace(
                source=self.name,
                source_id="node/4242",
                name="Pet Natural Fallback Tijuca",
                category=query.category,
                address="Rua Conde de Bonfim, 900",
                neighborhood=query.neighborhood or "Tijuca",
                city=query.city,
                phone="+55 21 99999-1111",
                website="https://petnaturalfallback.example.com.br",
            )
        ]


@pytest.mark.asyncio
async def test_pipeline_end_to_end_with_local_file_and_no_network(tmp_path: Path) -> None:
    sample_input = tmp_path / "places.json"
    sample_input.write_text(
        """
        [
          {
            "source_id": "p1",
            "name": "Empório Pet Tijuca Natural",
            "category": "pet_shop",
            "address": "Rua Haddock Lobo, 120",
            "neighborhood": "Tijuca",
            "city": "Rio de Janeiro",
            "phone": "+55 21 98888-7777",
            "website": "https://emporiopettijuca.example.com.br"
          }
        ]
        """,
        encoding="utf-8",
    )

    db_path = tmp_path / "cache.sqlite3"
    out_json = tmp_path / "hitl_queue.json"
    out_csv = tmp_path / "hitl_queue.csv"

    records, summary = await run_pipeline(
        provider_name="local_file",
        city="Rio de Janeiro",
        neighborhood="Tijuca",
        category="pet_shop",
        limit=10,
        input_file=sample_input,
        db_path=db_path,
        output_json=out_json,
        output_csv=out_csv,
    )

    assert len(records) == 1
    assert summary["total_leads"] == 1
    assert out_json.exists()
    assert out_csv.exists()


@pytest.mark.asyncio
async def test_pipeline_falls_back_from_overpass_to_nominatim(tmp_path: Path) -> None:
    records, summary = await run_pipeline(
        provider_name="overpass",
        city="Rio de Janeiro",
        neighborhood="Tijuca",
        category="pet_shop",
        limit=5,
        db_path=tmp_path / "cache.sqlite3",
        output_json=tmp_path / "hitl_queue.json",
        output_csv=tmp_path / "hitl_queue.csv",
        provider=_FailingOverpassProvider(),
        fallback_provider=_HealthyNominatimProvider(),
    )

    assert len(records) == 1
    assert records[0]["lead"]["place"]["name"] == "Pet Natural Fallback Tijuca"
    assert summary["requested_provider"] == "overpass"
    assert summary["provider"] == "nominatim"