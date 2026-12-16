from dotenv import load_dotenv
load_dotenv()
import argparse
import csv
import json
from datetime import UTC, datetime
from pathlib import Path

from src.filters import SeenCreatorsLedger, apply_heuristic_filters
from src.ingest import (
    deduplicate_profiles,
    load_creators_from_json,
    load_creators_from_text,
)
from src.qualifier import CreatorQualifier
from src.ranker import rank_and_batch_creators
from src.schemas import CreatorEvaluation, CreatorRawProfile, RankedCreatorRecord


def load_input_profiles(input_path: Path) -> list[CreatorRawProfile]:
    suffix = input_path.suffix.lower()
    if suffix == ".json":
        profiles = load_creators_from_json(input_path)
    else:
        profiles = load_creators_from_text(input_path)
    return deduplicate_profiles(profiles)


def export_results(
    ranked_records: list[RankedCreatorRecord],
    batches: list[list[RankedCreatorRecord]],
    output_dir: Path,
    run_id: str,
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)

    full_json_path = output_dir / f"ranked_creators_{run_id}.json"
    full_csv_path = output_dir / f"ranked_creators_{run_id}.csv"
    quota_csv_path = output_dir / f"quota_batch_1_{run_id}.csv"

    full_json_path.write_text(
        json.dumps([r.model_dump(mode="json") for r in ranked_records], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    fieldnames = [
        "rank_position",
        "batch_index",
        "selected_for_quota",
        "handle",
        "display_name",
        "followers_count",
        "engagement_rate",
        "gmv_raw",
        "categories",
        "approved",
        "tier",
        "focus_pet_type",
        "dog_fit_score",
        "natural_fit_score",
        "content_quality_score",
        "overall_score",
        "justification",
        "outreach_message",
    ]

    def write_csv(path: Path, records: list[RankedCreatorRecord]) -> None:
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in records:
                writer.writerow(
                    {
                        "rank_position": r.rank_position,
                        "batch_index": r.batch_index,
                        "selected_for_quota": r.selected_for_quota,
                        "handle": r.profile.handle,
                        "display_name": r.profile.display_name or "",
                        "followers_count": r.profile.followers_count if r.profile.followers_count is not None else "",
                        "engagement_rate": r.profile.engagement_rate if r.profile.engagement_rate is not None else "",
                        "gmv_raw": r.profile.gmv_raw or "",
                        "categories": "; ".join(r.profile.categories),
                        "approved": r.evaluation.approved,
                        "tier": r.evaluation.tier.value,
                        "focus_pet_type": r.evaluation.focus_pet_type,
                        "dog_fit_score": r.evaluation.dog_fit_score,
                        "natural_fit_score": r.evaluation.natural_fit_score,
                        "content_quality_score": r.evaluation.content_quality_score,
                        "overall_score": r.evaluation.overall_score,
                        "justification": r.evaluation.justification,
                        "outreach_message": r.evaluation.outreach_message or "",
                    }
                )

    write_csv(full_csv_path, ranked_records)
    batch_1 = batches[0] if batches else []
    write_csv(quota_csv_path, batch_1)

    return {
        "full_json": full_json_path,
        "full_csv": full_csv_path,
        "quota_batch_1_csv": quota_csv_path,
    }


def main() -> None:
    base_dir = Path(__file__).resolve().parent.parent

    parser = argparse.ArgumentParser(description="Pipeline de prospecção de criadores TikTok Shop - Amor de Pitucos")
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="Caminho para o arquivo bruto (.json ou .txt) em data/raw/",
    )
    parser.add_argument(
        "--state",
        type=Path,
        default=base_dir / "data" / "state" / "seen_creators.json",
        help="Caminho do ledger de histórico/idempotência",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=base_dir / "data" / "processed",
        help="Diretório de saída dos resultados ranqueados",
    )
    parser.add_argument("--quota", type=int, default=50, help="Limite de criadores aprovados no lote principal")
    parser.add_argument("--min-followers", type=int, default=1000, help="Mínimo de seguidores no filtro heurístico")
    parser.add_argument("--max-followers", type=int, default=None, help="Máximo de seguidores no filtro heurístico")
    parser.add_argument("--min-engagement", type=float, default=None, help="Taxa mínima de engajamento (%%%%)")
    parser.add_argument("--cooldown-days", type=int, default=90, help="Janela de bloqueio para repetição (dias)")
    parser.add_argument("--model", type=str, default="gemini-3.5-flash-lite", help="Modelo Gemini para qualificação")
    parser.add_argument(
        "--include-rejected",
        action="store_true",
        help="Inclui também criadores reprovados no ranking final exportado",
    )
    parser.add_argument(
        "--mark-invited",
        action="store_true",
        help="Marca os criadores do lote 1 como convidados no ledger",
    )

    args = parser.parse_args()

    profiles = load_input_profiles(args.input)
    ledger = SeenCreatorsLedger(state_path=args.state)
    qualifier = CreatorQualifier(model=args.model)

    evaluated_pairs: list[tuple[CreatorRawProfile, CreatorEvaluation]] = []
    skipped_count = 0
    error_count = 0

    print(f"Perfis únicos carregados: {len(profiles)}")

    for profile in profiles:
        heuristic = apply_heuristic_filters(
            profile=profile,
            ledger=ledger,
            min_followers=args.min_followers,
            max_followers=args.max_followers,
            min_engagement_rate=args.min_engagement,
            cooldown_days=args.cooldown_days,
        )
        if not heuristic.passed:
            skipped_count += 1
            reason_str = " | ".join(heuristic.reasons)
            print(f"[FILTRO] @{profile.handle} ignorado: {reason_str}")
            ledger.record_seen(handle=profile.handle, status=f"filtered: {reason_str}")
            continue

        try:
            evaluation = qualifier.evaluate(profile)
            evaluated_pairs.append((profile, evaluation))
            ledger.record_seen(
                handle=profile.handle,
                status="approved" if evaluation.approved else "rejected",
                score=evaluation.overall_score,
            )
            print(
                f"[OK] @{profile.handle} -> approved={evaluation.approved} | "
                f"tier={evaluation.tier.value} | score={evaluation.overall_score}"
            )
        except Exception as exc:
            error_count += 1
            print(f"[ERRO] @{profile.handle} falhou na qualificação: {exc}")
            ledger.record_seen(handle=profile.handle, status="llm_error")

    ranked_records, batches = rank_and_batch_creators(
        evaluated_items=evaluated_pairs,
        weekly_quota=args.quota,
        include_rejected=args.include_rejected,
    )

    if args.mark_invited and batches:
        for item in batches[0]:
            ledger.record_seen(
                handle=item.profile.handle,
                status="invited_batch_1",
                score=item.evaluation.overall_score,
                invited=True,
            )

    ledger.save()

    run_id = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    exported = export_results(
        ranked_records=ranked_records,
        batches=batches,
        output_dir=args.output_dir,
        run_id=run_id,
    )

    approved_total = sum(1 for r in ranked_records if r.evaluation.approved)
    batch_1_count = len(batches[0]) if batches else 0

    print("\n=== Resumo da Execução ===")
    print(f"Avaliados via LLM: {len(evaluated_pairs)} | Filtrados/Ignorados: {skipped_count} | Erros: {error_count}")
    print(f"Aprovados: {approved_total} | Lotes gerados: {len(batches)} | Lote 1 (cota {args.quota}): {batch_1_count}")
    print(f"JSON completo: {exported['full_json']}")
    print(f"CSV completo: {exported['full_csv']}")
    print(f"CSV lote 1 (convites): {exported['quota_batch_1_csv']}")


if __name__ == "__main__":
    main()
