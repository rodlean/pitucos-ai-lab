from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

import openpyxl
from models import (
    TERMINAL_BLOCKED_STATUSES,
    CreatorOutreachRecord,
    OutreachStateStore,
    OutreachStatus,
    RankedCreatorInput,
    RunTelemetry,
)

TIKTOK_MAX_BATCH_SIZE = 100


def load_state(state_path: Path) -> OutreachStateStore:
    if not state_path.exists():
        return OutreachStateStore()
    return OutreachStateStore.model_validate_json(state_path.read_text(encoding="utf-8"))


def save_state(state: OutreachStateStore, state_path: Path) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(state.model_dump_json(indent=2), encoding="utf-8")


def find_latest_ranked_json(processed_dir: Path) -> Path:
    files = sorted(
        processed_dir.glob("ranked_creators_*.json"),
        key=lambda p: (p.stat().st_mtime, p.name),
        reverse=True,
    )
    if not files:
        raise FileNotFoundError(f"Nenhum ranked_creators_*.json encontrado em {processed_dir}")
    return files[0]


def parse_ranked_creators(json_path: Path) -> list[RankedCreatorInput]:
    raw = json.loads(json_path.read_text(encoding="utf-8"))
    items = (
        raw
        if isinstance(raw, list)
        else (raw.get("creators") or raw.get("results") or raw.get("items") or [])
    )

    seen: set[str] = set()
    parsed: list[RankedCreatorInput] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        creator = RankedCreatorInput.from_raw_record(item)
        if creator.handle not in seen:
            seen.add(creator.handle)
            parsed.append(creator)

    parsed.sort(key=lambda c: (c.rank_position, -c.overall_score, c.handle))
    return parsed


def export_batch_xlsx(
    ranked_json: Path,
    template_xlsx: Path,
    output_dir: Path,
    state_path: Path,
    limit: int = TIKTOK_MAX_BATCH_SIZE,
    include_previously_exported: bool = False,
) -> Path:
    if not (1 <= limit <= TIKTOK_MAX_BATCH_SIZE):
        raise ValueError(f"O limite deve estar entre 1 e {TIKTOK_MAX_BATCH_SIZE}.")
    if not template_xlsx.exists():
        raise FileNotFoundError(f"Template oficial não encontrado: {template_xlsx}")

    state = load_state(state_path)
    candidates = parse_ranked_creators(ranked_json)

    eligible: list[RankedCreatorInput] = []
    skipped_count = 0

    for c in candidates:
        existing = state.records.get(c.handle)
        if existing:
            blocked = set(TERMINAL_BLOCKED_STATUSES)
            if not include_previously_exported:
                blocked.update({OutreachStatus.EXPORTED_BATCH, OutreachStatus.UPLOADED_OK})
            if existing.status in blocked:
                skipped_count += 1
                continue
        eligible.append(c)

    selected = eligible[:limit]
    if not selected:
        raise RuntimeError("Nenhum criador elegível restante para exportar neste lote.")

    wb = openpyxl.load_workbook(template_xlsx)
    ws = wb.active

    if ws.max_row >= 2:
        ws.delete_rows(2, ws.max_row)

    for idx, creator in enumerate(selected, start=2):
        ws.cell(idx, 1, creator.handle)

    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = output_dir / f"batch_upload_creators_{len(selected)}_{stamp}.xlsx"
    wb.save(out_path)

    for creator in selected:
        record = state.records.get(creator.handle) or CreatorOutreachRecord(handle=creator.handle)
        record.rank_position = creator.rank_position
        record.overall_score = creator.overall_score
        record.status = OutreachStatus.EXPORTED_BATCH
        record.batch_file = out_path.name
        record.touch()
        state.records[creator.handle] = record

    telemetry = RunTelemetry(
        step="export_batch_template",
        total_candidates=len(candidates),
        eligible_exported=len(selected),
        skipped_idempotent=skipped_count,
        output_artifact=str(out_path),
    )
    state.telemetry_history.append(telemetry)
    save_state(state, state_path)

    print(f"[OK] Arquivo gerado: {out_path}")
    print(f"     Candidatos lidos : {len(candidates)}")
    print(f"     Exportados lote  : {len(selected)}")
    print(f"     Ignorados (state): {skipped_count}")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Exporta lote HITL no template oficial do TikTok Shop.")
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--ranked-json", type=Path, default=None)
    parser.add_argument("--template", type=Path, default=Path("data/templates/creator_template.xlsx"))
    parser.add_argument("--state", type=Path, default=Path("data/state/outreach_state.json"))
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--reexport", action="store_true", help="Permite reexportar handles já exportados/uploaded.")
    args = parser.parse_args()

    ranked_path = args.ranked_json or find_latest_ranked_json(args.processed_dir)
    export_batch_xlsx(
        ranked_json=ranked_path,
        template_xlsx=args.template,
        output_dir=args.processed_dir,
        state_path=args.state,
        limit=args.limit,
        include_previously_exported=args.reexport,
    )


if __name__ == "__main__":
    main()
