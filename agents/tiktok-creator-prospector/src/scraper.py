import json
import re
import time
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

from src.schemas import CreatorRawProfile


def _parse_compact_number(raw: str | None) -> int | None:
    if not raw:
        return None
    cleaned = raw.strip().lower().replace(",", ".")
    match = re.search(r"(\d+(?:\.\d+)?)\s*(k|mil|m)?", cleaned)
    if not match:
        return None
    val = float(match.group(1))
    suffix = match.group(2)
    if suffix in ("k", "mil"):
        val *= 1_000
    elif suffix == "m":
        val *= 1_000_000
    return int(round(val))


def _parse_percentage(raw: str | None) -> float | None:
    if not raw:
        return None
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*%", raw)
    if not match:
        return None
    return float(match.group(1).replace(",", "."))


def parse_dom_blocks(blocks: list[str]) -> list[CreatorRawProfile]:
    """Converte blocos de texto extraídos da tabela/lista do TikTok Shop em CreatorRawProfile."""
    profiles: list[CreatorRawProfile] = []

    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 2:
            continue

        handle_candidate = re.sub(r"[^a-zA-Z0-9._-]", "", lines[0].lstrip("@"))
        if not handle_candidate or len(handle_candidate) < 2:
            continue

        display_name = lines[1] if len(lines) > 1 else None
        followers: int | None = None
        engagement: float | None = None
        gmv_raw: str | None = None
        categories: list[str] = []

        for ln in lines[2:]:
            if "r$" in ln.lower() and gmv_raw is None:
                gmv_raw = ln
            if "%" in ln and engagement is None:
                engagement = _parse_percentage(ln)
            if followers is None and re.search(r"\b\d+(?:[.,]\d+)?\s*(?:k|mil|m)\b", ln.lower()):
                followers = _parse_compact_number(ln)
            if any(k in ln.lower() for k in ("pet", "beauty", "home", "fashion", "sports", "supplies", "food")):
                categories.append(ln)

        profiles.append(
            CreatorRawProfile(
                handle=handle_candidate,
                display_name=display_name,
                followers_count=followers,
                engagement_rate=engagement,
                gmv_raw=gmv_raw,
                categories=categories,
                bio_or_notes=" | ".join(lines[:6]),
                source="playwright_dom",
            )
        )

    return profiles


def collect_creators_playwright(
    output_path: Path,
    user_data_dir: Path,
    target_url: str = "https://seller-br.tiktok.com/affiliate/creator",
    scroll_steps: int = 8,
    scroll_pause_sec: float = 1.8,
    headless: bool = False,
    wait_for_enter: bool = True,
) -> list[CreatorRawProfile]:
    """
    Abre o TikTok Seller Center com sessão persistente e aguarda confirmação
    manual (sem limite de tempo) antes de iniciar a coleta e salvar o JSON.
    """
    user_data_dir.mkdir(parents=True, exist_ok=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    collected_blocks: list[str] = []
    seen_blocks: set[str] = set()

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            headless=headless,
            viewport={"width": 1440, "height": 900},
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(target_url, wait_until="domcontentloaded")

        if wait_for_enter:
            print("[Playwright] Faça login, aplique os filtros e deixe a lista pronta.")
            input("[Playwright] Quando estiver tudo pronto na tela, pressione ENTER aqui no terminal...")

        for _ in range(scroll_steps):
            texts: list[str] = page.evaluate(
                """() => {
                    const items = Array.from(document.querySelectorAll('tbody tr, [class*="creator-item"], [class*="CreatorCard"]'));
                    if (items.length > 0) {
                        return items.map(el => el.innerText || "").filter(Boolean);
                    }
                    return [document.body.innerText || ""];
                }"""
            )
            for t in texts:
                norm = re.sub(r"\n{2,}", "\n", t.strip())
                if norm and norm not in seen_blocks:
                    seen_blocks.add(norm)
                    collected_blocks.append(norm)

            page.mouse.wheel(0, 1200)
            time.sleep(scroll_pause_sec)

        context.close()

    profiles = parse_dom_blocks(collected_blocks)
    payload: list[dict[str, Any]] = [prof.model_dump(mode="json") for prof in profiles]
    output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return profiles
