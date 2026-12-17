from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from prospector.schemas import EnrichedLead, QualificationResult, RecommendedChannel


_PRIORITY_CITIES = {"rio de janeiro", "sao paulo", "niteroi"}


def _normalize(value: str | None) -> str:
    if not value:
        return ""
    decomposed = unicodedata.normalize("NFKD", value)
    without_accents = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", " ", without_accents)
    return " ".join(cleaned.casefold().split())


def load_reference_keys(reference_path: str | Path | None = None) -> set[str]:
    """Carrega chaves normalizadas de clientes/prospects de referencia para cruzamento."""
    path = Path(reference_path) if reference_path else Path("data/reference/pitucos_clientes_referencia.json")
    if not path.exists():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()

    keys: set[str] = set()
    if isinstance(data, list):
        for item in data:
            if not isinstance(item, dict):
                continue
            raw_keys = item.get("norm_keys")
            if isinstance(raw_keys, list):
                for k in raw_keys:
                    nk = _normalize(str(k))
                    if len(nk) >= 3:
                        keys.add(nk)
            for field in ("nome_exibicao", "loja", "razao_social", "cliente_pivot"):
                nk = _normalize(item.get(field))
                if len(nk) >= 3:
                    keys.add(nk)
    return keys


def qualify_lead(
    lead: EnrichedLead,
    reference_keys: set[str] | None = None,
) -> QualificationResult:
    """Qualifica um EnrichedLead com regras calibradas para o perfil B2B da Pitucos Natural."""
    place = lead.place
    website = lead.website_data
    signals = set(website.detected_signals) if website else set()
    emails = website.found_emails if website else []

    fit_score = 0
    facts: list[str] = []
    opportunities: list[str] = []
    catalog: list[str] = []

    # 1. Categoria do estabelecimento
    if place.category == "pet_shop":
        fit_score += 30
        facts.append("Categoria identificada como pet_shop.")
        catalog.extend(["petiscos naturais de giro rapido", "display de balcao"])
    elif place.category in {"veterinary", "pet_care"}:
        fit_score += 22
        facts.append(f"Categoria identificada como {place.category}.")
        catalog.extend(["petiscos funcionais/naturais", "kit amostra para clientes"])
    else:
        fit_score += 5
        facts.append("Categoria nao especificada ou desconhecida.")

    # 2. Sinais extraidos do site (alinhamento com alimentacao natural e canais)
    if "natural_food" in signals:
        fit_score += 30
        facts.append("Site menciona termos ligados a produtos naturais/artesanais.")
        opportunities.append("Alto alinhamento com linha propria de petiscos naturais.")
    if "grooming_care" in signals:
        fit_score += 15
        facts.append("Site indica servicos de banho/tosa/estetica ou day care.")
        opportunities.append("Oportunidade de venda por impulso na recepcao/pos-banho.")
    if "veterinary" in signals:
        fit_score += 10
        facts.append("Site menciona atendimento veterinario/clinica.")
        opportunities.append("Possibilidade de recomendacao funcional/natural.")
    if "ecommerce" in signals:
        fit_score += 10
        facts.append("Site possui sinais de loja virtual/delivery.")
        opportunities.append("Potencial para combos recorrentes e kits digitais.")

    # 3. Praca geografica (calibrada com base historica em RJ e SP)
    city_norm = _normalize(place.city)
    if city_norm in _PRIORITY_CITIES:
        fit_score += 12
        facts.append(f"Cidade prioritaria ({place.city}) com aderencia logistica e base comprovada.")
    elif city_norm:
        fit_score += 5
        facts.append(f"Cidade fora do nucleo principal ({place.city}); avaliar frete/volume.")

    # 4. Disponibilidade de canais de contato
    has_phone = bool(place.phone and place.phone.strip())
    has_email = bool(emails)
    if has_phone:
        fit_score += 5
        facts.append("Telefone disponivel para contato direto/WhatsApp.")
    if has_email:
        fit_score += 5
        facts.append("E-mail encontrado no site.")

    # 5. Cruzamento opcional com a base de referencia local da Pitucos Natural
    norm_place_name = _normalize(place.name)
    if reference_keys and norm_place_name:
        if norm_place_name in reference_keys or any(
            len(k) >= 6 and (k in norm_place_name or norm_place_name in k) for k in reference_keys
        ):
            fit_score += 10
            facts.append("Correspondencia encontrada na base de referencia local da Pitucos Natural.")
            opportunities.append("Cruzar historico de compras/recorrencia antes da abordagem.")

    if not catalog:
        catalog.append("kit inicial de petiscos naturais")

    fit_score = max(0, min(100, fit_score))

    channel: RecommendedChannel
    if has_email:
        channel = "email"
    elif has_phone:
        channel = "phone_or_whatsapp"
    elif place.website:
        channel = "instagram_or_visit"
    else:
        channel = "none"

    if fit_score >= 70:
        priority = "alta"
    elif fit_score >= 40:
        priority = "media"
    else:
        priority = "baixa"

    rationale = (
        f"Score {fit_score}/100 (prioridade {priority}). "
        f"Sinais: {sorted(signals) if signals else ['nenhum']}; "
        f"contatos: {'telefone' if has_phone else '-'}/{'email' if has_email else '-'}; "
        f"canal sugerido: {channel}."
    )

    return QualificationResult(
        fit_score=fit_score,
        priority=priority,
        recommended_channel=channel,
        rationale=rationale,
        key_facts=facts,
        opportunities=opportunities,
        suggested_catalog=catalog,
    )