import json
import re
from pathlib import Path
from typing import Any

from src.schemas import CreatorRawProfile


def parse_count_pt_en(raw_value: str | int | float | None) -> int | None:
    if raw_value is None:
        return None
    if isinstance(raw_value, (int, float)):
        return int(raw_value)

    text = str(raw_value).strip().lower()
    if not text or text in {"-", "n/a", "null", "none"}:
        return None

    text = text.replace("r$", "").replace("$", "").strip()

    multiplier = 1.0
    if re.search(r"\b(mil|k)\b", text) or text.endswith("k"):
        multiplier = 1_000.0
        text = re.sub(r"\b(mil|k)\b|k$", "", text).strip()
    elif re.search(r"\b(mi|m|milh[aã]o|milh[oõ]es)\b", text):
        multiplier = 1_000_000.0
        text = re.sub(r"\b(mi|m|milh[aã]o|milh[oõ]es)\b", "", text).strip()

    # Trata separadores de milhar e decimal (ex.: 111.3 ou 26,4)
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")
    elif "," in text:
        parts = text.split(",")
        if len(parts[-1]) == 3 and len(parts[0]) <= 3:
            text = text.replace(",", "")
        else:
            text = text.replace(",", ".")
    elif "." in text:
        parts = text.split(".")
        if len(parts[-1]) == 3 and multiplier == 1.0:
            text = text.replace(".", "")

    match = re.search(r"[-+]?\d+(?:\.\d+)?", text)
    if not match:
        return None

    return int(round(float(match.group(0)) * multiplier))


def parse_percentage(raw_value: str | int | float | None) -> float | None:
    if raw_value is None:
        return None
    if isinstance(raw_value, (int, float)):
        return float(raw_value)

    cleaned = str(raw_value).replace("%", "").replace(",", ".").strip()
    match = re.search(r"[-+]?\d+(?:\.\d+)?", cleaned)
    return float(match.group(0)) if match else None


def _extract_from_dict(item: dict[str, Any], source_type: str) -> CreatorRawProfile | None:
    handle = (
        item.get("handle")
        or item.get("creator_handle")
        or item.get("username")
        or item.get("unique_id")
        or item.get("creator_name")
    )
    if not handle:
        return None

    categories = item.get("categories") or item.get("category") or []
    badges = item.get("badges") or item.get("tags") or []

    followers = (
        item.get("followers_count")
        if item.get("followers_count") is not None
        else item.get("follower_cnt") or item.get("followers")
    )
    engagement = (
        item.get("engagement_rate")
        if item.get("engagement_rate") is not None
        else item.get("engagement") or item.get("avg_engagement_rate")
    )
    gmv = item.get("gmv_raw") or item.get("gmv") or item.get("est_gmv") or item.get("sales")

    return CreatorRawProfile(
        handle=str(handle),
        display_name=item.get("display_name") or item.get("nickname") or item.get("name"),
        level=str(item["level"]) if item.get("level") is not None else None,
        categories=categories,
        followers_count=parse_count_pt_en(followers),
        audience_summary=item.get("audience_summary") or item.get("audience"),
        engagement_rate=parse_percentage(engagement),
        gmv_raw=str(gmv) if gmv is not None else None,
        badges=badges,
        bio_or_notes=item.get("bio") or item.get("bio_or_notes") or item.get("intro"),
        source_type=source_type,  # type: ignore[arg-type]
    )


def _find_creator_dicts(payload: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(payload, list):
        for entry in payload:
            if isinstance(entry, dict):
                if any(k in entry for k in ("handle", "creator_handle", "username", "unique_id", "nickname")):
                    found.append(entry)
                else:
                    found.extend(_find_creator_dicts(entry))
    elif isinstance(payload, dict):
        for value in payload.values():
            if isinstance(value, (dict, list)):
                found.extend(_find_creator_dicts(value))
    return found


def load_creators_from_json(file_path: str | Path) -> list[CreatorRawProfile]:
    path = Path(file_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    raw_items = _find_creator_dicts(data)

    profiles: list[CreatorRawProfile] = []
    for item in raw_items:
        parsed = _extract_from_dict(item, source_type="xhr_json")
        if parsed is not None:
            profiles.append(parsed)
    return profiles


def load_creators_from_text(file_path: str | Path) -> list[CreatorRawProfile]:
    """Parser inicial para blocos de texto copiados da tabela do Find creators."""
    path = Path(file_path)
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    profiles: list[CreatorRawProfile] = []
    current_handle: str | None = None
    current_block: list[str] = []

    handle_pattern = re.compile(r"^@?[a-zA-Z0-9._]{2,30}$")
    ignored_tokens = {"invite", "fast growing", "spotlight creator"}

    def flush_block() -> None:
        nonlocal current_handle, current_block
        if not current_handle:
            return

        joined = " | ".join(current_block)
        level_match = re.search(r"\bLv\.\s*\d+\b", joined, re.IGNORECASE)
        followers_match = re.search(
            r"(\d+(?:[.,]\d+)?\s*(?:K|M|mil|mi)?)\s*,?\s*(?:Male|Female|Homens|Mulheres)",
            joined,
            re.IGNORECASE,
        )
        audience_match = re.search(
            r"((?:Male|Female|Homens|Mulheres)\s+\d+(?:[.,]\d+)?%\s*,?\s*[\d+–-]*)",
            joined,
            re.IGNORECASE,
        )
        pct_matches = re.findall(r"(\d+(?:[.,]\d+)?)\s*%", joined)
        gmv_match = re.search(r"(R\$\s*\d+(?:[.,]\d+)?\s*(?:mil|mi|m|ml)?)", joined, re.IGNORECASE)

        categories: list[str] = []
        for token in current_block:
            if "pet supplies" in token.lower() or "home improvement" in token.lower():
                categories.append(token.strip())

        badges = [
            token
            for token in current_block
            if token.lower() in {"fast growing", "spotlight creator"}
        ]

        engagement = parse_percentage(pct_matches[-1]) if pct_matches else None

        profiles.append(
            CreatorRawProfile(
                handle=current_handle,
                display_name=current_block[0] if current_block else None,
                level=level_match.group(0) if level_match else None,
                categories=categories,
                followers_count=parse_count_pt_en(followers_match.group(1)) if followers_match else None,
                audience_summary=audience_match.group(1).strip() if audience_match else None,
                engagement_rate=engagement,
                gmv_raw=gmv_match.group(1).strip() if gmv_match else None,
                badges=badges,
                bio_or_notes=joined[:400] if joined else None,
                source_type="table_text",
            )
        )
        current_handle = None
        current_block = []

    for line in lines:
        lower = line.lower()
        if lower in ignored_tokens:
            continue
        if handle_pattern.match(line) and not re.match(r"^\d+(?:[.,]\d+)?[kKmM%]?$", line):
            flush_block()
            current_handle = line
        elif current_handle:
            current_block.append(line)

    flush_block()
    return profiles


def deduplicate_profiles(profiles: list[CreatorRawProfile]) -> list[CreatorRawProfile]:
    seen: set[str] = set()
    unique: list[CreatorRawProfile] = []
    for profile in profiles:
        if profile.handle not in seen:
            seen.add(profile.handle)
            unique.append(profile)
    return unique
