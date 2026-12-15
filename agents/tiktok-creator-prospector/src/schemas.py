from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class CreatorTier(str, Enum):
    TIER_1 = "tier_1"
    TIER_2 = "tier_2"
    TIER_3 = "tier_3"
    REJECTED = "rejected"


class CreatorRawProfile(BaseModel):
    handle: str = Field(..., min_length=1)
    display_name: str | None = Field(default=None)
    level: str | None = Field(default=None)
    categories: list[str] = Field(default_factory=list)
    followers_count: int | None = Field(default=None, ge=0)
    audience_summary: str | None = Field(default=None)
    engagement_rate: float | None = Field(default=None, ge=0.0)
    gmv_raw: str | None = Field(default=None)
    badges: list[str] = Field(default_factory=list)
    bio_or_notes: str | None = Field(default=None)
    source_type: Literal["xhr_json", "table_text", "pdf_export", "manual"] = Field(default="table_text")
    captured_at: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("handle")
    @classmethod
    def normalize_handle(cls, value: str) -> str:
        cleaned = value.strip().lstrip("@").lower()
        if not cleaned:
            raise ValueError("Handle do criador não pode ser vazio.")
        return cleaned

    @field_validator("categories", "badges", mode="before")
    @classmethod
    def split_if_string(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


class HeuristicFilterResult(BaseModel):
    handle: str
    passed: bool
    reasons: list[str] = Field(default_factory=list)


class CreatorEvaluation(BaseModel):
    handle: str
    approved: bool
    tier: CreatorTier
    dog_fit_score: int = Field(..., ge=0, le=100)
    natural_fit_score: int = Field(..., ge=0, le=100)
    content_quality_score: int = Field(..., ge=0, le=100)
    overall_score: float = Field(..., ge=0.0, le=100.0)
    focus_pet_type: Literal["dogs", "cats", "mixed_pets", "non_pet", "unclear"] = Field(default="unclear")
    justification: str = Field(..., min_length=10)
    red_flags: list[str] = Field(default_factory=list)
    outreach_message: str | None = Field(default=None)


class RankedCreatorRecord(BaseModel):
    profile: CreatorRawProfile
    evaluation: CreatorEvaluation
    rank_position: int | None = Field(default=None, ge=1)
    selected_for_quota: bool = Field(default=False)
    batch_index: int | None = Field(default=None, ge=1)


class SeenCreatorEntry(BaseModel):
    handle: str
    last_seen_at: datetime
    last_invited_at: datetime | None = None
    last_status: str = Field(default="evaluated")
    last_score: float | None = None
    times_seen: int = Field(default=1, ge=1)
