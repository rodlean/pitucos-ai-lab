from __future__ import annotations

from prospector.hitl.queue import build_hitl_queue, export_queue_csv, export_queue_json
from prospector.schemas import EnrichedLead, RawPlace, WebsiteSnapshot


def test_build_hitl_queue_scores_deduplicates_and_exports(tmp_path) -> None:
    strong_place = RawPlace(
        source="overpass",
        source_id="node/1",
        name="Pet Natural Tijuca",
        category="pet_shop",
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

    queue = build_hitl_queue([weak_lead, strong_lead, duplicate_lead])

    assert len(queue) == 2
    assert queue[0].lead.place.name == "Pet Natural Tijuca"
    assert queue[0].hitl_status == "approved_for_review"
    assert queue[0].qualification.recommended_channel == "email"
    assert queue[0].qualification.fit_score >= 80

    assert queue[1].lead.place.name == "Lugar Sem Dados"
    assert queue[1].hitl_status == "discarded"

    json_path = export_queue_json(queue, tmp_path / "queue.json")
    csv_path = export_queue_csv(queue, tmp_path / "queue.csv")
    assert json_path.exists()
    assert csv_path.exists()
    assert "Pet Natural Tijuca" in csv_path.read_text(encoding="utf-8")