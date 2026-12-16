from __future__ import annotations

import argparse
from pathlib import Path

import openpyxl
from export_batch_template import load_state, save_state
from models import (
    CreatorOutreachRecord,
    OutreachStatus,
    RunTelemetry,
)


def classify_error_reason(reason: str) -> OutreachStatus:
    normalized = reason.strip().lower()
    if "doesn't exist" in normalized or "does not exist" in normalized or "not exist" in normalized:
        return OutreachStatus.ACCOUNT_NOT_FOUND
    if "shop account" in normalized or "linked with a shop" in normalized:
        return OutreachStatus.SHOP_ACCOUNT_CONFLICT
    return OutreachStatus.SKIPPED


def read_batch_usernames(batch_xlsx: Path) -> list[str]:
    wb = openpyxl.load_workbook(batch_xlsx, data_only=True)
    ws = wb.active
    handles: list[str] = []
    for r in range(2, ws.max_row + 1):
        val = ws.cell(r, 1).value
        if val:
            cleaned = str(val).strip().lstrip("@").lower()
            if cleaned and cleaned not in handles:
                handles.append(cleaned)
    return handles


def read_error_file(error_xlsx: Path) -> dict[str, str]:
    wb = openpyxl.load_workbook(error_xlsx, data_only=True)
    ws = wb.active
    errors: dict[str, str] = {}
    for r in range(2, ws.max_row + 1):
        raw_user = ws.cell(r, 1).value
        raw_reason = ws.cell(r, 2).value
        if raw_user:
            handle = str(raw_user).strip().lstrip("@").lower()
            errors[handle] = str(raw_reason or "Unknown batch error").strip()
    return errors


def reconcile_batch_result(
    batch_xlsx: Path,
    error_xlsx: Path | None,
    state_path: Path,
    shop_conflicts: list[str] | None = None,
    invited_handles: list[str] | None = None,
) -> None:
    if not batch_xlsx.exists():
        raise FileNotFoundError(f"Arquivo de lote enviado não encontrado: {batch_xlsx}")

    state = load_state(state_path)
    submitted = read_batch_usernames(batch_xlsx)
    errors = read_error_file(error_xlsx) if (error_xlsx and error_xlsx.exists()) else {}

    uploaded_ok = 0
    not_found = 0
    shop_conflict_count = 0

    for handle in submitted:
        record = state.records.get(handle) or CreatorOutreachRecord(handle=handle)
        record.batch_file = batch_xlsx.name

        if handle in errors:
            reason = errors[handle]
            status = classify_error_reason(reason)
            record.status = status
            record.last_error_reason = reason
            if status == OutreachStatus.ACCOUNT_NOT_FOUND:
                not_found += 1
            elif status == OutreachStatus.SHOP_ACCOUNT_CONFLICT:
                shop_conflict_count += 1
        else:
            record.status = OutreachStatus.UPLOADED_OK
            record.last_error_reason = None
            uploaded_ok += 1

        record.touch()
        state.records[handle] = record

    for raw_h in shop_conflicts or []:
        h = raw_h.strip().lstrip("@").lower()
        if not h:
            continue
        rec = state.records.get(h) or CreatorOutreachRecord(handle=h)
        rec.status = OutreachStatus.SHOP_ACCOUNT_CONFLICT
        rec.last_error_reason = "The invitation failed because the creator is linked with a shop account."
        rec.touch()
        state.records[h] = rec
        shop_conflict_count += 1

    for raw_h in invited_handles or []:
        h = raw_h.strip().lstrip("@").lower()
        if not h:
            continue
        rec = state.records.get(h) or CreatorOutreachRecord(handle=h)
        rec.status = OutreachStatus.INVITED
        rec.last_error_reason = None
        rec.touch()
        state.records[h] = rec

    telemetry = RunTelemetry(
        step="reconcile_errors",
        total_candidates=len(submitted),
        uploaded_ok=uploaded_ok,
        failed_not_found=not_found,
        failed_shop_conflict=shop_conflict_count,
        output_artifact=str(state_path),
    )
    state.telemetry_history.append(telemetry)
    save_state(state, state_path)

    print(f"[OK] Reconciliação concluída -> {state_path}")
    print(f"     Submetidos no lote     : {len(submitted)}")
    print(f"     Carregados (uploaded)  : {uploaded_ok}")
    print(f"     Account doesn't exist  : {not_found}")
    print(f"     Shop account conflict  : {shop_conflict_count}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Reconcilia resultados e erros do Batch Upload no estado local.")
    parser.add_argument("--batch-xlsx", type=Path, required=True, help="Planilha .xlsx enviada ao TikTok.")
    parser.add_argument("--error-xlsx", type=Path, default=None, help="Planilha error_file.xlsx baixada do TikTok.")
    parser.add_argument("--state", type=Path, default=Path("data/state/outreach_state.json"))
    parser.add_argument(
        "--shop-conflict",
        nargs="*",
        default=[],
        help="Handles que falharam no convite por vínculo com shop account (ex: jubienala).",
    )
    parser.add_argument(
        "--invited",
        nargs="*",
        default=[],
        help="Handles efetivamente convidados com sucesso.",
    )
    args = parser.parse_args()

    reconcile_batch_result(
        batch_xlsx=args.batch_xlsx,
        error_xlsx=args.error_xlsx,
        state_path=args.state,
        shop_conflicts=args.shop_conflict,
        invited_handles=args.invited,
    )


if __name__ == "__main__":
    main()
