from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
from typing import Any

from prospector.enrichment.cache import EnrichmentCache
from prospector.enrichment.website_enricher import WebsiteEnricher
from prospector.hitl.queue import build_hitl_queue, export_queue_csv, export_queue_json
from prospector.providers.base import PlaceProvider
from prospector.providers.local_file import LocalFileProvider, ProviderError
from prospector.providers.nominatim import NominatimProvider
from prospector.providers.overpass import OverpassProvider
from prospector.schemas import PlaceCategory, RawPlace, SearchQuery


def build_provider(provider_name: str, input_file: Path | None) -> PlaceProvider:
    if provider_name == "local_file":
        return LocalFileProvider(file_path=input_file)
    if provider_name == "overpass":
        return OverpassProvider()
    if provider_name == "nominatim":
        return NominatimProvider()
    raise ValueError(f"Provedor não suportado: {provider_name}")


async def _fetch_places_with_fallback(
    provider_name: str,
    primary_provider: PlaceProvider,
    query: SearchQuery,
    fallback_provider: PlaceProvider | None = None,
) -> tuple[list[RawPlace], str]:
    try:
        places = await primary_provider.search(query)
        return places, provider_name
    except ProviderError:
        if provider_name == "overpass" and fallback_provider is not None:
            places = await fallback_provider.search(query)
            return places, "nominatim"
        raise


async def run_pipeline(
    provider_name: str = "local_file",
    city: str = "Rio de Janeiro",
    neighborhood: str | None = None,
    category: PlaceCategory = "pet_shop",
    limit: int = 20,
    input_file: Path | None = None,
    db_path: Path = Path("data/enrichment_cache.sqlite3"),
    output_json: Path = Path("data/hitl_queue.json"),
    output_csv: Path = Path("data/hitl_queue.csv"),
    provider: PlaceProvider | None = None,
    fallback_provider: PlaceProvider | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    primary = provider or build_provider(provider_name, input_file)
    fallback = fallback_provider if fallback_provider is not None else (
        NominatimProvider() if provider_name == "overpass" else None
    )

    query = SearchQuery(
        city=city,
        neighborhood=neighborhood,
        category=category,
        limit=limit,
    )

    places, active_provider = await _fetch_places_with_fallback(
        provider_name=provider_name,
        primary_provider=primary,
        query=query,
        fallback_provider=fallback,
    )

    cache = EnrichmentCache(db_path=db_path)
    enricher = WebsiteEnricher(cache=cache)
    enriched_leads = await enricher.enrich_many(places)

    queue_items = build_hitl_queue(enriched_leads)
    export_queue_json(queue_items, output_json)
    export_queue_csv(queue_items, output_csv)
    queue_records = [item.model_dump(mode="json") for item in queue_items]

    summary: dict[str, Any] = {
        "total_leads": len(queue_records),
        "provider": active_provider,
        "requested_provider": provider_name,
        "city": city,
        "neighborhood": neighborhood,
        "category": category,
        "output_json": str(output_json),
        "output_csv": str(output_csv),
    }
    return queue_records, summary


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pipeline local-first de prospecção B2B pet")
    parser.add_argument(
        "--provider",
        choices=["local_file", "overpass", "nominatim"],
        default="local_file",
        help="Provedor de descoberta de estabelecimentos",
    )
    parser.add_argument("--city", default="Rio de Janeiro", help="Cidade alvo")
    parser.add_argument("--neighborhood", default=None, help="Bairro alvo opcional")
    parser.add_argument(
        "--category",
        choices=["pet_shop", "veterinary", "pet_care", "other"],
        default="pet_shop",
        help="Categoria de estabelecimento",
    )
    parser.add_argument("--limit", type=int, default=20, help="Limite máximo de leads")
    parser.add_argument("--input-file", type=Path, default=None, help="Arquivo JSON/CSV para local_file")
    parser.add_argument("--db-path", type=Path, default=Path("data/enrichment_cache.sqlite3"))
    parser.add_argument("--output-json", type=Path, default=Path("data/hitl_queue.json"))
    parser.add_argument("--output-csv", type=Path, default=Path("data/hitl_queue.csv"))
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    _, summary = asyncio.run(
        run_pipeline(
            provider_name=args.provider,
            city=args.city,
            neighborhood=args.neighborhood,
            category=args.category,
            limit=args.limit,
            input_file=args.input_file,
            db_path=args.db_path,
            output_json=args.output_json,
            output_csv=args.output_csv,
        )
    )
    print("Resumo da execução:", summary)


if __name__ == "__main__":
    main()