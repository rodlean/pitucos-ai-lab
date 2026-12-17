from __future__ import annotations

from prospector.schemas import EnrichedLead, QualificationResult, RecommendedChannel


def qualify_lead(lead: EnrichedLead) -> QualificationResult:
    """Qualifica um EnrichedLead usando regras determinísticas transparentes (sem custo de API)."""
    place = lead.place
    website = lead.website_data
    signals = set(website.detected_signals) if website else set()
    emails = website.found_emails if website else []

    score = 0
    facts: list[str] = []
    opportunities: list[str] = []
    catalog: list[str] = []

    if place.category == "pet_shop":
        score += 30
        facts.append("Categoria identificada como pet_shop.")
        catalog.extend(["petiscos naturais de giro rápido", "display de balcão"])
    elif place.category in {"veterinary", "pet_care"}:
        score += 20
        facts.append(f"Categoria identificada como {place.category}.")
        catalog.extend(["petiscos funcionais/naturais", "kit amostra para clientes"])
    else:
        score += 5
        facts.append("Categoria não especificada ou desconhecida.")

    if "natural_food" in signals:
        score += 30
        facts.append("Site menciona termos ligados a produtos naturais/artesanais.")
        opportunities.append("Alto alinhamento com linha própria de petiscos naturais.")
    if "grooming_care" in signals:
        score += 15
        facts.append("Site menciona banho, tosa, estética ou creche.")
        opportunities.append("Venda cruzada pós-banho/tosa ou balcão de espera.")
    if "ecommerce" in signals:
        score += 10
        facts.append("Site apresenta sinais de e-commerce/delivery.")
        opportunities.append("Potencial para revenda online além do ponto físico.")
    if "veterinary" in signals and place.category != "veterinary":
        score += 5
        facts.append("Site menciona atendimento veterinário.")

    if emails:
        score += 10
        facts.append(f"E-mail público encontrado: {emails[0]}.")
    if place.phone:
        score += 5
        facts.append(f"Telefone disponível: {place.phone}.")
    if place.website:
        score += 5
        facts.append(f"Website informado: {place.website}.")

    score = min(score, 100)

    channel: RecommendedChannel
    if emails:
        channel = "email"
    elif place.phone:
        channel = "phone_or_whatsapp"
    elif place.website:
        channel = "instagram_or_visit"
    else:
        channel = "none"

    if not catalog:
        catalog.append("apresentação institucional + amostra")

    neighborhood_part = f" em {place.neighborhood}" if place.neighborhood else ""
    draft = (
        f"Olá, equipe da {place.name}! Vi o trabalho de vocês{neighborhood_part} "
        f"e acredito que nossa linha de petiscos naturais pode agregar bem ao atendimento. "
        f"Posso enviar uma apresentação curta e condições para parceiros?"
    )

    return QualificationResult(
        fit_score=score,
        observed_facts=facts,
        inferred_opportunities=opportunities,
        suggested_catalog=catalog,
        recommended_channel=channel,
        draft_message=draft,
    )