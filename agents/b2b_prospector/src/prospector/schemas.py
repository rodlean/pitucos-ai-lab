from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, field_validator


PlaceCategory = Literal["pet_shop", "veterinary", "pet_care", "unknown"]
EnrichmentStatus = Literal["enriched", "cached", "no_website", "failed"]
RecommendedChannel = Literal["email", "phone_or_whatsapp", "instagram_or_visit", "none"]
HITLStatus = Literal["approved_for_review", "needs_manual_check", "discarded"]


class SearchQuery(BaseModel):
    city: str = Field(..., min_length=2)
    neighborhood: str | None = None
    category: PlaceCategory = "pet_shop"
    limit: int = Field(default=30, ge=1, le=200)

    @field_validator("city", "neighborhood", mode="before")
    @classmethod
    def _clean_text(cls, v: object) -> object:
        if isinstance(v, str):
            cleaned = " ".join(v.strip().split())
            return cleaned or None
        return v


class RawPlace(BaseModel):
    source: str = Field(..., min_length=1)
    source_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    category: PlaceCategory = "unknown"
    address: str | None = None
    neighborhood: str | None = None
    city: str | None = None
    phone: str | None = None
    website: str | None = None
    email: str | None = None
    razao_social: str | None = None
    porte: str | None = None
    cnae_principal: str | None = None
    possible_accounting_email: bool = False
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)

    @field_validator(
        "name",
        "address",
        "neighborhood",
        "city",
        "phone",
        "website",
        "email",
        "razao_social",
        "porte",
        "cnae_principal",
        mode="before",
    )
    @classmethod
    def _normalize_optional_str(cls, v: object) -> object:
        if isinstance(v, str):
            cleaned = " ".join(v.strip().split())
            return cleaned or None
        return v

    @field_validator("possible_accounting_email", mode="before")
    @classmethod
    def _normalize_accounting_flag(cls, v: object) -> bool:
        if isinstance(v, bool):
            return v
        if isinstance(v, str):
            return v.strip().casefold() in {"1", "true", "sim", "yes"}
        return bool(v)

    @field_validator("website")
    @classmethod
    def _normalize_website(cls, v: str | None) -> str | None:
        if not v:
            return None
        if not v.startswith(("http://", "https://")):
            return f"https://{v}"
        return v


class WebsiteSnapshot(BaseModel):
    url: str
    title: str | None = None
    meta_description: str | None = None
    text_excerpt: str = ""
    found_emails: list[str] = Field(default_factory=list)
    detected_signals: list[str] = Field(default_factory=list)


class EnrichedLead(BaseModel):
    place: RawPlace
    status: EnrichmentStatus = "no_website"
    attempts: int = Field(default=0, ge=0)
    error: str | None = None
    website_data: WebsiteSnapshot | None = None


class QualificationResult(BaseModel):
    fit_score: int = Field(..., ge=0, le=100)
    observed_facts: list[str] = Field(default_factory=list)
    inferred_opportunities: list[str] = Field(default_factory=list)
    suggested_catalog: list[str] = Field(default_factory=list)
    recommended_channel: RecommendedChannel = "none"
    draft_message: str = ""


class HITLQueueItem(BaseModel):
    dedup_key: str
    lead: EnrichedLead
    qualification: QualificationResult
    hitl_status: HITLStatus
    decision_reason: str