from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from prospector.qualification.scorer import qualify_lead
from prospector.schemas import EnrichedLead, HITLQueueItem, HITLStatus


def build_dedup_key(lead: EnrichedLead) -> str:
    place = lead.place
    base = "|".join(
        [
            (place.name or "").strip().casefold(),
            (place.website or "").strip().casefold(),
            (place.address or "").strip().casefold(),
        ]
    )
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:16]


def build_hitl_queue(
    leads: list[EnrichedLead],
    min_review_score: int = 50,
    min_manual_score: int = 25,
) -> list[HITLQueueItem]:
    seen_keys: set[str] = set()
    queue: list[HITLQueueItem] = []

    for lead in leads:
        key = build_dedup_key(lead)
        if key in seen_keys:
            continue
        seen_keys.add(key)

        qualification = qualify_lead(lead)
        status: HITLStatus
        if qualification.fit_score >= min_review_score and qualification.recommended_channel != "none":
            status = "approved_for_review"
            reason = f"Score {qualification.fit_score} >= {min_review_score} com canal ({qualification.recommended_channel})."
        elif qualification.fit_score >= min_manual_score:
            status = "needs_manual_check"
            reason = f"Score {qualification.fit_score} intermediário ou sem canal direto."
        else:
            status = "discarded"
            reason = f"Score {qualification.fit_score} abaixo do corte mínimo ({min_manual_score})."

        queue.append(
            HITLQueueItem(
                dedup_key=key,
                lead=lead,
                qualification=qualification,
                hitl_status=status,
                decision_reason=reason,
            )
        )

    queue.sort(key=lambda item: item.qualification.fit_score, reverse=True)
    return queue


def export_queue_json(queue: list[HITLQueueItem], output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [item.model_dump() for item in queue]
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def export_queue_csv(queue: list[HITLQueueItem], output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "dedup_key",
        "hitl_status",
        "fit_score",
        "name",
        "category",
        "neighborhood",
        "recommended_channel",
        "phone",
        "website",
        "emails",
        "suggested_catalog",
        "decision_reason",
        "draft_message",
    ]
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for item in queue:
            emails = item.lead.website_data.found_emails if item.lead.website_data else []
            writer.writerow(
                {
                    "dedup_key": item.dedup_key,
                    "hitl_status": item.hitl_status,
                    "fit_score": item.qualification.fit_score,
                    "name": item.lead.place.name,
                    "category": item.lead.place.category,
                    "neighborhood": item.lead.place.neighborhood or "",
                    "recommended_channel": item.qualification.recommended_channel,
                    "phone": item.lead.place.phone or "",
                    "website": item.lead.place.website or "",
                    "emails": "; ".join(emails),
                    "suggested_catalog": "; ".join(item.qualification.suggested_catalog),
                    "decision_reason": item.decision_reason,
                    "draft_message": item.qualification.draft_message,
                }
            )
    return path