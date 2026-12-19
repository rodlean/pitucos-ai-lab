from __future__ import annotations

import json
from pathlib import Path

from prospector.hitl.queue import build_hitl_queue, export_queue_csv, export_queue_json
from prospector.schemas import EnrichedLead, RawPlace, WebsiteSnapshot


def test_build_hitl_queue_scores_deduplicates_and_exports(tmp_path: Path) -> None:
    strong_place = RawPlace(
        source="overpass",
        source_id="node/1",
        name="Pet Natural Tijuca",
        category="pet_shop",
        porte="ME",
        neighborhood="Tijuca",
        phone="+55 21 99999-0001",
        website="https://petnatural.example.com",
    )
    strong_lead = EnrichedLead(
        place=strong_place,
        status="enriched",
        attempts=1,
        website_data=WebsiteSnapshot(
            url="https://petnatural.example.com",
            title="Pet Natural",
            found_emails=["contato@petnatural.example.com"],
            detected_signals=["natural_food", "grooming_care"],
        ),
    )

    duplicate_lead = EnrichedLead(
        place=strong_place.model_copy(update={"source_id": "node/99"}),
        status="cached",
        attempts=0,
        website_data=strong_lead.website_data,
    )

    weak_lead = EnrichedLead(
        place=RawPlace(source="local_file", source_id="2", name="Lugar Sem Dados", category="unknown"),
        status="no_website",
        attempts=0,
    )

    missing_ref = tmp_path / "nao_existe.json"
    queue = build_hitl_queue([weak_lead, strong_lead, duplicate_lead], reference_path=missing_ref)

    assert len(queue) == 2
    assert queue[0].lead.place.name == "Pet Natural Tijuca"
    assert queue[0].lead.place.porte == "ME"
    assert queue[0].hitl_status == "approved_for_review"
    assert queue[0].qualification.recommended_channel in {"email", "phone_or_whatsapp"}
    assert queue[1].hitl_status == "discarded"

    out_json = export_queue_json(queue, tmp_path / "queue.json")
    out_csv = export_queue_csv(queue, tmp_path / "queue.csv")
    assert out_json.exists()
    assert out_csv.exists()


def test_build_hitl_queue_applies_reference_bonus_and_flags_accounting_email(tmp_path: Path) -> None:
    ref_file = tmp_path / "pitucos_clientes_referencia.json"
    ref_file.write_text(
        json.dumps(
            [
                {
                    "nome_exibicao": "Empório Pet Tijuca",
                    "norm_keys": ["emporio pet tijuca", "felipe"],
                }
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    place = RawPlace(
        source="local_file",
        source_id="10",
        name="Empório Pet Tijuca",
        category="pet_shop",
        porte="ME",
        neighborhood="Tijuca",
        city="Rio de Janeiro",
        phone="+55 21 98888-1111",
        email="REGULARIZACAO@CONTABIL.COM.BR",
        possible_accounting_email=True,
    )
    lead_matched = EnrichedLead(place=place, status="no_website", attempts=0)
    lead_first_name_only = EnrichedLead(
        place=place.model_copy(
            update={
                "source_id": "11",
                "name": "FELIPE AUGUSTO DE ARAUJO MACIEL 15717298790",
                "possible_accounting_email": False,
            }
        ),
        status="no_website",
        attempts=0,
    )

    queue_no_ref = build_hitl_queue([lead_matched], reference_path=tmp_path / "vazio.json")
    queue_with_ref = build_hitl_queue([lead_matched, lead_first_name_only], reference_path=ref_file)

    score_without = queue_no_ref[0].qualification.fit_score
    matched_item = next(i for i in queue_with_ref if i.lead.place.name == "Empório Pet Tijuca")
    first_name_item = next(i for i in queue_with_ref if "FELIPE AUGUSTO" in i.lead.place.name)

    assert matched_item.qualification.fit_score > score_without
    assert "Correspondencia encontrada na base de referencia local" in " ".join(matched_item.qualification.observed_facts)
    assert "Correspondencia encontrada na base de referencia local" not in " ".join(first_name_item.qualification.observed_facts)
    assert matched_item.qualification.fit_score <= 100
    assert matched_item.lead.place.possible_accounting_email is True
    assert "contabilidade" in matched_item.decision_reason.lower()