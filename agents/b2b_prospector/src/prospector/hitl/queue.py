from __future__ import annotations

import csv
import inspect
import json
from pathlib import Path
from typing import Iterable

from prospector.qualification.scorer import load_reference_keys, qualify_lead
from prospector.schemas import EnrichedLead, HITLQueueItem


def _make_dedup_key(lead: EnrichedLead) -> str:
    place = lead.place
    return (
        f"{(place.name or '').strip().lower()}|"
        f"{(place.address or '').strip().lower()}|"
        f"{(place.neighborhood or '').strip().lower()}"
    )


def _deduplicate_leads(leads: Iterable[EnrichedLead]) -> list[tuple[str, EnrichedLead]]:
    seen: set[str] = set()
    unique: list[tuple[str, EnrichedLead]] = []
    for lead in leads:
        key = _make_dedup_key(lead)
        if key in seen:
            continue
        seen.add(key)
        unique.append((key, lead))
    return unique


def _call_qualify_lead(lead: EnrichedLead, reference_keys: set[str]):
    params = inspect.signature(qualify_lead).parameters
    if "reference_keys" in params:
        return qualify_lead(lead, reference_keys=reference_keys)
    return qualify_lead(lead)


def build_hitl_queue(
    leads: Iterable[EnrichedLead],
    reference_path: str | Path | None = None,
) -> list[HITLQueueItem]:
    """Deduplica leads, qualifica com base na Pitucos Natural e monta a fila HITL ordenada."""
    deduped = _deduplicate_leads(leads)
    reference_keys = load_reference_keys(reference_path)

    items: list[HITLQueueItem] = []
    for dedup_key, lead in deduped:
        qualification = _call_qualify_lead(lead, reference_keys)
        has_phone = bool(lead.place.phone and lead.place.phone.strip())
        has_site_email = bool(lead.website_data and lead.website_data.found_emails)
        has_direct_email = bool(
            (lead.place.email and not lead.place.possible_accounting_email) or has_site_email
        )
        has_contact = has_phone or has_direct_email

        fit_score = qualification.fit_score
        acct_note = " (e-mail com indicio de contabilidade)" if lead.place.possible_accounting_email else ""

        if fit_score < 40 and not has_contact:
            hitl_status = "discarded"
            decision_reason = f"Fit score baixo ({fit_score}) sem canal de contato direto{acct_note}."
        elif has_contact and fit_score >= 40:
            hitl_status = "approved_for_review"
            decision_reason = f"Fit score adequado ({fit_score}) com canal de contato disponivel{acct_note}."
        else:
            hitl_status = "needs_manual_check"
            decision_reason = f"Fit score {fit_score} requer verificacao manual de fit ou contato{acct_note}."

        items.append(
            HITLQueueItem(
                lead=lead,
                qualification=qualification,
                dedup_key=dedup_key,
                hitl_status=hitl_status,
                decision_reason=decision_reason,
            )
        )

    items.sort(key=lambda item: item.qualification.fit_score, reverse=True)
    return items


def export_queue_json(items: Iterable[HITLQueueItem], output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [item.model_dump(mode="json") for item in items]
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def export_queue_csv(items: Iterable[HITLQueueItem], output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    for item in items:
        place = item.lead.place
        qual = item.qualification
        summary_text = (
            getattr(qual, "draft_message", None)
            or " | ".join(getattr(qual, "observed_facts", []) or [])
        )
        rows.append(
            {
                "name": place.name,
                "category": place.category,
                "porte": place.porte,
                "neighborhood": place.neighborhood,
                "city": place.city,
                "phone": place.phone,
                "email": place.email,
                "possible_accounting_email": place.possible_accounting_email,
                "website": place.website,
                "fit_score": qual.fit_score,
                "recommended_channel": qual.recommended_channel,
                "hitl_status": item.hitl_status,
                "decision_reason": item.decision_reason,
                "summary": summary_text,
            }
        )

    fieldnames = [
        "name",
        "category",
        "porte",
        "neighborhood",
        "city",
        "phone",
        "email",
        "possible_accounting_email",
        "website",
        "fit_score",
        "recommended_channel",
        "hitl_status",
        "decision_reason",
        "summary",
    ]
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path