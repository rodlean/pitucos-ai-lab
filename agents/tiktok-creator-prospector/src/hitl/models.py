from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class OutreachStatus(str, Enum):
    PENDING = "pending"
    EXPORTED_BATCH = "exported_batch"
    UPLOADED_OK = "uploaded_ok"
    ACCOUNT_NOT_FOUND = "account_not_found"
    SHOP_ACCOUNT_CONFLICT = "shop_account_conflict"
    INVITED = "invited"
    SKIPPED = "skipped"


TERMINAL_BLOCKED_STATUSES = {
    OutreachStatus.ACCOUNT_NOT_FOUND,
    OutreachStatus.SHOP_ACCOUNT_CONFLICT,
    OutreachStatus.INVITED,
    OutreachStatus.SKIPPED,
}


class RankedCreatorInput(BaseModel):
    handle: str = Field(..., min_length=1)
    rank_position: int = Field(default=999_999, ge=1)
    overall_score: float = Field(default=0.0, ge=0.0)
    category: str | None = None
    gmv: float | None = None

    @field_validator("handle", mode="before")
    @classmethod
    def normalize_handle(cls, v: Any) -> str:
        cleaned = str(v or "").strip().lstrip("@").lower()
        if not cleaned:
            raise ValueError("Handle vazio inválido")
        return cleaned

    @classmethod
    def from_raw_record(cls, raw: dict[str, Any]) -> RankedCreatorInput:
        profile = raw.get("profile") if isinstance(raw.get("profile"), dict) else {}
        evaluation = raw.get("evaluation") if isinstance(raw.get("evaluation"), dict) else {}

        handle = raw.get("handle") or profile.get("handle") or ""
        rank = raw.get("rank_position") or 999_999
        score = (
            raw.get("overall_score")
            if raw.get("overall_score") is not None
            else evaluation.get("overall_score", 0.0)
        )
        category = raw.get("category") or profile.get("category")
        gmv = raw.get("gmv") if raw.get("gmv") is not None else profile.get("gmv")

        return cls(
            handle=handle,
            rank_position=int(rank),
            overall_score=float(score),
            category=category,
            gmv=float(gmv) if isinstance(gmv, (int, float)) else None,
        )


class CreatorOutreachRecord(BaseModel):
    handle: str
    status: OutreachStatus = OutreachStatus.PENDING
    rank_position: int = 999_999
    overall_score: float = 0.0
    last_error_reason: str | None = None
    batch_file: str | None = None
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    def touch(self) -> None:
        self.updated_at = datetime.now(UTC)


class RunTelemetry(BaseModel):
    step: str
    executed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    total_candidates: int = 0
    eligible_exported: int = 0
    skipped_idempotent: int = 0
    uploaded_ok: int = 0
    failed_not_found: int = 0
    failed_shop_conflict: int = 0
    output_artifact: str | None = None


class OutreachStateStore(BaseModel):
    version: str = "1.0.0"
    records: dict[str, CreatorOutreachRecord] = Field(default_factory=dict)
    telemetry_history: list[RunTelemetry] = Field(default_factory=list)
