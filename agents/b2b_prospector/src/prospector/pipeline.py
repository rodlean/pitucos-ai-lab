from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
from pydantic import BaseModel, Field
from prospector.enrichment.cache import EnrichmentCache
from prospector.enrichment.website_enricher import WebsiteEnricher
from prospector.hitl.queue import build_hitl_queue, export_queue_csv, export_queue_json
from prospector.providers.base import PlaceProvider
from prospector.providers.local_file import LocalFileProvider
from prospector.providers.overpass import OverpassProvider
from prospector.schemas import HITLQueueItem, PlaceCategory, SearchQuery


class PipelineSummary(BaseModel):
    provider: str
    discovered_count: int = Field(..., ge=0)
    queue_count: int = Field(..., ge=0)
    approved_for_review: int = Field(..., ge=0)
    needs_manual_check: int = Field(..., ge=0)
    discarded: int = Field(..., ge=0)
    json_output: str
    csv_output: str


async def run_pipeline(
    query: SearchQuery,
    provider: PlaceProvider,
    provider_name: str = "local_file",
    cache: EnrichmentCache | None = None,
    enricher: WebsiteEnricher | None = None,
    json_output: str | Path = "data/hitl_queue.json",
    csv_output: str | Path = "data/hitl_queue.csv",
    min_review_score: int = 50,
    min_manual_score: int = 25,
) -> tuple[list[HITLQueueItem], PipelineSummary]:
    places = await provider.search(query)
    active_cache = cache if cache is not None else EnrichmentCache()
    active_enricher = enricher if enricher is not None else WebsiteEnricher(cache=active_cache)

    enriched_leads = await active_enricher.enrich_many(places)
    queue = build_hitl_queue(
        enriched_leads,
        min_review_score=min_review_score,
        min_manual_score=min_manual_score,
    )

    saved_json = export_queue_json(queue, json_output)
    saved_csv = export_queue_csv(queue, csv_output)

    summary = PipelineSummary(
        provider=provider_name,
        discovered_count=len(places),
        queue_count=len(queue),
        approved_for_review=sum(1 for item in queue if item.hitl_status == "approved_for_review"),
        needs_manual_check=sum(1 for item in queue if item.hitl_status == "needs_manual_check"),
        discarded=sum(1 for item in queue if item.hitl_status == "discarded"),
        json_output=str(saved_json),
        csv_output=str(saved_csv),
    )
    return queue, summary


def _build_provider(provider_name: str, input_file: str | None) -> PlaceProvider:
    if provider_name == "local_file":
        path = Path(input_file) if input_file else Path("data/sample_places.json")
        return LocalFileProvider(path)
    if provider_name == "overpass":
        return OverpassProvider()
    raise ValueError(f"Provedor não suportado: {provider_name}")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Executa o pipeline local do ai-b2b-prospector.")
    parser.add_argument("--provider", choices=["local_file", "overpass"], default="local_file")
    parser.add_argument("--input-file", default=None, help="Caminho para JSON/CSV quando provider=local_file")
    parser.add_argument("--city", default="Rio de Janeiro")
    parser.add_argument("--neighborhood", default=None)
    parser.add_argument(
        "--category",
        choices=["pet_shop", "veterinary", "pet_care", "unknown"],
        default="pet_shop",
    )
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--json-out", default="data/hitl_queue.json")
    parser.add_argument("--csv-out", default="data/hitl_queue.csv")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    query = SearchQuery(
        city=args.city,
        neighborhood=args.neighborhood,
        category=args.category,  # type: ignore[arg-type]
        limit=args.limit,
    )
    provider = _build_provider(args.provider, args.input_file)
    _, summary = asyncio.run(
        run_pipeline(
            query=query,
            provider=provider,
            provider_name=args.provider,
            json_output=args.json_out,
            csv_output=args.csv_out,
        )
    )
    print(summary.model_dump_json(indent=2))


if __name__ == "__main__":
    main()