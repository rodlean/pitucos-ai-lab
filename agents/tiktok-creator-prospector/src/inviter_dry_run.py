from __future__ import annotations

import argparse
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

DEFAULT_INVITE_URL = (
    "https://seller-br.tiktok.com/affiliate/collaboration/target-invitation/create"
    "?enter_from=affiliate_creator_details&enter_method=target_invite"
    "&pair_source=author_recommend&creator_ids[0]=7494473417589425642"
    "&shop_region=BR&shop_id=7495032049375675737"
)

DEFAULT_INVITATION_TEXT = (
    "Olá, ! Acompanhamos seu conteúdo e adoramos a conexão com os cães. "
    "Aqui na Amor de Pitucos (Pitucos Natural) produzimos petiscos e mordedores 100% "
    "naturais para cachorros. Queremos te convidar para o nosso programa de afiliados "
    "no TikTok Shop, com comissão atrativa e amostra grátis para testar. Topa conhecer "
    "nossa linha?"
)


def find_latest_ranked_json(processed_dir: Path) -> Path:
    candidates = sorted(
        processed_dir.glob("ranked_creators_*.json"),
        key=lambda p: (p.stat().st_mtime, p.name),
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError(f"Nenhum arquivo ranked_creators_*.json encontrado em {processed_dir}")
    return candidates[0]


def find_browser_profile_dir(state_dir: Path) -> Path | None:
    if not state_dir.exists():
        return None
    for item in sorted(state_dir.iterdir()):
        if item.is_dir() and ("browser" in item.name.lower() or "profile" in item.name.lower()):
            return item
    return None


def load_invited_state(state_file: Path) -> dict[str, Any]:
    if not state_file.exists():
        return {"invited": {}}
    try:
        data = json.loads(state_file.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("invited"), dict):
            return data
    except Exception:
        pass
    return {"invited": {}}


def _normalize_entry(row: dict[str, Any]) -> dict[str, Any] | None:
    profile = row.get("profile") if isinstance(row.get("profile"), dict) else {}
    evaluation = row.get("evaluation") if isinstance(row.get("evaluation"), dict) else {}

    handle_raw = row.get("handle") or profile.get("handle") or ""
    handle = str(handle_raw).strip().lstrip("@")
    if not handle:
        return None

    approved_val = row.get("approved") if "approved" in row else evaluation.get("approved", True)
    is_approved = str(approved_val).strip().lower() in ("true", "1", "yes")
    if not is_approved:
        return None

    score_raw = row.get("overall_score") if row.get("overall_score") is not None else evaluation.get("overall_score", 0.0)
    try:
        overall_score = float(score_raw)
    except (TypeError, ValueError):
        overall_score = 0.0

    tier = row.get("tier") or evaluation.get("tier") or ""

    rank_raw = row.get("rank_position")
    try:
        rank_pos = int(rank_raw) if rank_raw is not None else 999999
    except (TypeError, ValueError):
        rank_pos = 999999

    return {
        "handle": handle,
        "overall_score": overall_score,
        "tier": tier,
        "rank_position": rank_pos,
    }


def extract_approved_handles(json_path: Path, limit: int | None = None) -> list[dict[str, Any]]:
    raw = json.loads(json_path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict):
        items = raw.get("creators") or raw.get("results") or raw.get("items") or []
    else:
        items = []

    approved: list[dict[str, Any]] = []
    for row in items:
        if not isinstance(row, dict):
            continue
        norm = _normalize_entry(row)
        if norm is not None:
            approved.append(norm)

    approved.sort(key=lambda r: (int(r["rank_position"]), -float(r["overall_score"] or 0.0)))
    return approved[:limit] if limit is not None else approved


def sanitize_text_for_seller_center(text: str, max_len: int = 500) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    return cleaned[:max_len]


def run_dry_run(
    input_json: Path,
    url: str | None,
    limit: int | None,
    headless: bool,
    invitation_name: str,
    invitation_text: str,
    pause_sec: int,
    fill_draft: bool,
) -> Path:
    base_dir = Path(".").resolve()
    state_dir = base_dir / "data" / "state"
    processed_dir = base_dir / "data" / "processed"
    invited_state_file = state_dir / "invited_creators.json"

    state = load_invited_state(invited_state_file)
    already_invited = state.get("invited", {})

    candidates = extract_approved_handles(input_json, limit=limit)
    pending = [c for c in candidates if str(c["handle"]).strip().lstrip("@").lower() not in already_invited]

    prepared_name = sanitize_text_for_seller_center(invitation_name, max_len=30)
    prepared_text = sanitize_text_for_seller_center(invitation_text, max_len=500)

    report: dict[str, Any] = {
        "mode": "DRY_RUN_SAFE (NO_SEND_CLICK)",
        "fill_draft_enabled": fill_draft,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "source_json": str(input_json),
        "target_url": url or DEFAULT_INVITE_URL,
        "invitation_name": prepared_name,
        "invitation_text_preview": prepared_text,
        "invitation_text_length": len(prepared_text),
        "total_approved_in_slice": len(candidates),
        "skipped_already_invited": len(candidates) - len(pending),
        "planned_creators_count": len(pending),
        "planned_creators": pending,
        "actions_log": [],
    }

    print("=== DRY RUN SEGURO: CONVITE EM LOTE (SEM CLIQUE EM SEND) ===")
    print(f"Arquivo fonte       : {input_json.name}")
    print(f"Aprovados na fatia  : {len(candidates)}")
    print(f"Já convidados (skip): {len(candidates) - len(pending)}")
    print(f"Alvos no dry run    : {len(pending)}")
    print(f"Nome do convite     : {prepared_name!r} ({len(prepared_name)}/30)")
    print(f"Tamanho do texto    : {len(prepared_text)}/500 caracteres")
    print(f"Preencher rascunho  : {fill_draft}")

    profile_dir = find_browser_profile_dir(state_dir)
    target_url = url or DEFAULT_INVITE_URL

    with sync_playwright() as p:
        if profile_dir:
            context = p.chromium.launch_persistent_context(
                user_data_dir=str(profile_dir),
                headless=headless,
            )
            page = context.pages[0] if context.pages else context.new_page()
        else:
            browser = p.chromium.launch(headless=headless)
            context = browser.new_context()
            page = context.new_page()

        try:
            print(f"[NAV] Navegando para {target_url} ...")
            page.goto(target_url, wait_until="domcontentloaded", timeout=45000)
            try:
                page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:
                pass
            page.wait_for_timeout(3500)

            name_input = page.locator("input[placeholder='Invitation name']").first
            msg_textarea = page.locator("textarea[maxlength='500'], textarea").first
            search_input = page.locator("input[placeholder*='Search creators']").first
            insert_user_btn = page.get_by_role("button", name="Insert creator username").first

            print(
                "[DOM ] "
                f"name_visible={name_input.count() > 0 and name_input.is_visible()} | "
                f"textarea_visible={msg_textarea.count() > 0 and msg_textarea.is_visible()} | "
                f"insert_user_btn={insert_user_btn.count() > 0 and insert_user_btn.is_visible()} | "
                f"search_creators_visible={search_input.count() > 0 and search_input.is_visible()}"
            )

            if fill_draft:
                if name_input.count() > 0 and name_input.is_visible():
                    name_input.fill(prepared_name)
                    report["actions_log"].append({"step": "fill_invitation_name", "value": prepared_name})
                    print(f"[DRAFT] Preenchido Invitation name: {prepared_name!r}")
                else:
                    print("[WARN ] Campo Invitation name não visível; pulando preenchimento.")

                if msg_textarea.count() > 0 and msg_textarea.is_visible():
                    msg_textarea.fill(prepared_text)
                    report["actions_log"].append({"step": "fill_invitation_text", "chars": len(prepared_text)})
                    print(f"[DRAFT] Preenchido Invitation text ({len(prepared_text)} chars).")
                else:
                    print("[WARN ] Textarea de convite não visível; pulando preenchimento.")

            for idx, item in enumerate(report["planned_creators"], start=1):
                h = item["handle"]
                can_search = search_input.count() > 0 and search_input.is_visible()
                msg = (
                    f"[DRY-RUN #{idx:02d}] Rank #{item['rank_position']} @{h} "
                    f"(search_input_visible={can_search}) -> SEM enviar convite."
                )
                print(msg)
                report["actions_log"].append(
                    {
                        "step": "simulate_creator_lookup",
                        "index": idx,
                        "rank_position": item["rank_position"],
                        "handle": h,
                        "search_input_visible": can_search,
                        "sent": False,
                    }
                )

            if not headless and pause_sec > 0:
                print(f"[HOLD] Mantendo janela aberta por {pause_sec}s para você conferir o rascunho/DOM...")
                page.wait_for_timeout(pause_sec * 1000)
        finally:
            context.close()

    report_path = processed_dir / f"dry_run_invite_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[OK] Relatório do dry run salvo em: {report_path}")
    return report_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Dry run seguro para rascunho e simulação de convite em lote.")
    parser.add_argument("--input", type=Path, default=None, help="Caminho do ranked_creators_*.json (padrão: mais recente).")
    parser.add_argument("--url", type=str, default=os.getenv("TIKTOK_INVITE_URL") or DEFAULT_INVITE_URL, help="URL da tela de convite.")
    parser.add_argument("--limit", type=int, default=5, help="Quantidade máxima de aprovados no dry run (padrão: 5).")
    parser.add_argument("--headless", action="store_true", help="Roda sem interface gráfica (padrão: janela visível).")
    parser.add_argument("--name", type=str, default="Pitucos Lote 01", help="Nome do convite (máx 30 chars).")
    parser.add_argument("--text", type=str, default=DEFAULT_INVITATION_TEXT, help="Texto base do convite (máx 500 chars).")
    parser.add_argument("--pause-sec", type=int, default=12, help="Segundos de pausa com janela aberta para inspeção.")
    parser.add_argument("--fill-draft", action="store_true", help="Preenche nome e texto na tela (continua SEM clicar em Send).")
    args = parser.parse_args()

    processed_dir = Path(".").resolve() / "data" / "processed"
    input_json = args.input or find_latest_ranked_json(processed_dir)
    run_dry_run(
        input_json=input_json,
        url=args.url,
        limit=args.limit,
        headless=args.headless,
        invitation_name=args.name,
        invitation_text=args.text,
        pause_sec=args.pause_sec,
        fill_draft=args.fill_draft,
    )


if __name__ == "__main__":
    main()
