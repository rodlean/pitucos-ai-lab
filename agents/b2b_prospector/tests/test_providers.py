from __future__ import annotations

import pytest
from prospector.providers.local_file import LocalFileProvider, ProviderError
from prospector.schemas import SearchQuery


@pytest.mark.asyncio
async def test_local_file_provider_normalizes_and_filters(tmp_path) -> None:
    sample = tmp_path / "places.json"
    sample.write_text(
        """
        [
          {
            "source_id": "1",
            "name": "  Mundo Pet   Tijuca ",
            "category": "pet_shop",
            "neighborhood": "Tijuca",
            "city": "Rio de Janeiro",
            "website": "mundopet.example.com"
          },
          {
            "source_id": "2",
            "name": "Vet Copacabana",
            "category": "veterinary",
            "neighborhood": "Copacabana",
            "city": "Rio de Janeiro"
          }
        ]
        """,
        encoding="utf-8",
    )

    provider = LocalFileProvider(sample)
    query = SearchQuery(city="Rio de Janeiro", neighborhood="Tijuca", category="pet_shop", limit=10)
    results = await provider.search(query)

    assert len(results) == 1
    assert results[0].name == "Mundo Pet Tijuca"
    assert results[0].website == "https://mundopet.example.com"
    assert results[0].source == "local_file"


@pytest.mark.asyncio
async def test_local_file_provider_missing_file_raises() -> None:
    provider = LocalFileProvider("nao_existe_123.json")
    with pytest.raises(ProviderError):
        await provider.search(SearchQuery(city="Rio de Janeiro"))