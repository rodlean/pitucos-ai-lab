import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.schemas import CreatorRawProfile, HeuristicFilterResult, SeenCreatorEntry


class SeenCreatorsLedger:
    """Controle local de histórico para idempotência e janela de repetição (ex.: 90 dias)."""

    def __init__(self, state_path: str | Path = "tiktok-creator-prospector/data/state/seen_creators.json") -> None:
        self.state_path = Path(state_path)
        self.entries: dict[str, SeenCreatorEntry] = {}
        self._load()

    def _load(self) -> None:
        if not self.state_path.exists():
            self.entries = {}
            return
        raw = json.loads(self.state_path.read_text(encoding="utf-8"))
        for item in raw:
            entry = SeenCreatorEntry.model_validate(item)
            self.entries[entry.handle.lower()] = entry

    def save(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [
            entry.model_dump(mode="json")
            for entry in sorted(self.entries.values(), key=lambda e: e.handle)
        ]
        self.state_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    def get(self, handle: str) -> SeenCreatorEntry | None:
        return self.entries.get(handle.strip().lstrip("@").lower())

    def was_recently_seen_or_invited(
        self,
        handle: str,
        cooldown_days: int = 90,
        reference_time: datetime | None = None,
    ) -> tuple[bool, str | None]:
        entry = self.get(handle)
        if not entry:
            return False, None

        now = reference_time or datetime.now(timezone.utc)
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)

        last_ref = entry.last_invited_at or entry.last_seen_at
        if last_ref.tzinfo is None:
            last_ref = last_ref.replace(tzinfo=timezone.utc)

        cutoff = now - timedelta(days=cooldown_days)
        if last_ref >= cutoff:
            ref_label = "convidado" if entry.last_invited_at else "avaliado"
            return True, f"Já {ref_label} dentro da janela de {cooldown_days} dias ({last_ref.date().isoformat()})."

        return False, None

    def record_seen(
        self,
        handle: str,
        status: str = "evaluated",
        score: float | None = None,
        invited: bool = False,
        seen_at: datetime | None = None,
    ) -> SeenCreatorEntry:
        normalized = handle.strip().lstrip("@").lower()
        now = seen_at or datetime.now(timezone.utc)
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)

        existing = self.entries.get(normalized)
        if existing:
            existing.last_seen_at = now
            existing.last_status = status
            if score is not None:
                existing.last_score = score
            existing.times_seen += 1
            if invited:
                existing.last_invited_at = now
            return existing

        created = SeenCreatorEntry(
            handle=normalized,
            last_seen_at=now,
            last_invited_at=now if invited else None,
            last_status=status,
            last_score=score,
            times_seen=1,
        )
        self.entries[normalized] = created
        return created


def apply_heuristic_filters(
    profile: CreatorRawProfile,
    ledger: SeenCreatorsLedger | None = None,
    min_followers: int = 1000,
    max_followers: int | None = None,
    min_engagement_rate: float | None = None,
    cooldown_days: int = 90,
) -> HeuristicFilterResult:
    """Filtro determinístico rápido antes de gastar tokens com o LLM."""
    reasons: list[str] = []

    if ledger is not None:
        blocked, msg = ledger.was_recently_seen_or_invited(profile.handle, cooldown_days=cooldown_days)
        if blocked and msg:
            reasons.append(msg)

    if profile.followers_count is not None:
        if profile.followers_count < min_followers:
            reasons.append(f"Seguidores abaixo do mínimo ({profile.followers_count} < {min_followers}).")
        if max_followers is not None and profile.followers_count > max_followers:
            reasons.append(f"Seguidores acima do máximo ({profile.followers_count} > {max_followers}).")

    if min_engagement_rate is not None and profile.engagement_rate is not None:
        if profile.engagement_rate < min_engagement_rate:
            reasons.append(
                f"Taxa de engajamento abaixo do mínimo ({profile.engagement_rate}% < {min_engagement_rate}%)."
            )

    combined_text = " ".join(
        [
            " ".join(profile.categories),
            " ".join(profile.badges),
            profile.bio_or_notes or "",
            profile.display_name or "",
        ]
    ).lower()

    has_pet_signal = any(
        term in combined_text
        for term in ("pet", "cão", "cães", "cachorro", "dog", "filhote", "veterin", "natural")
    )
    if profile.categories and not has_pet_signal:
        reasons.append(f"Sem sinal de nicho pet/cães nas categorias/contexto ({', '.join(profile.categories)}).")

    return HeuristicFilterResult(
        handle=profile.handle,
        passed=len(reasons) == 0,
        reasons=reasons,
    )
