import os
import re
import time

from google import genai
from google.genai import types

from src.schemas import CreatorEvaluation, CreatorRawProfile, CreatorTier

SYSTEM_INSTRUCTION = """
Você é um analista de parcerias e afiliados especializado no nicho pet brasileiro,
atuando para a marca Amor de Pitucos (Pitucos Natural), que vende petiscos e
mordedores 100% naturais para cães no TikTok Shop.

Avalie cada criador com rigor prático:
1. Priorize criadores com conexão real com CÃES (rotina canina, educação/comportamento,
   saúde/bem-estar, vida com cachorro) e afinidade com alimentação/cuidados NATURAIS.
2. Penalize ou reprove perfis focados exclusivamente em gatos, perfis fora do nicho pet
   (ex.: casa/construção/achadinhos genéricos sem relação com cães) ou sinais de baixa
   autenticidade quando o contexto indicar isso.
3. Preencha CreatorEvaluation respeitando os limites de score (0-100) e coerência entre
   approved, tier e overall_score:
   - tier_1: forte fit com cães e produtos naturais, alto potencial de conversão (ex.: overall_score >= 75).
   - tier_2: bom fit, vale convidar após tier_1 (ex.: overall_score entre 55 e 74).
   - tier_3: fit moderado/secundário.
   - rejected: não alinhado ao público de cães ou à proposta natural da marca (approved = false).
4. Quando approved = true, escreva uma outreach_message curta, natural, direta e
   personalizada ao perfil/contexto do criador, convidando para parceria de afiliados de
   petiscos e mordedores 100% naturais para cães da Amor de Pitucos. Se approved = false,
   deixe outreach_message como null.
"""


class CreatorQualifier:
    def __init__(
        self,
        model: str = "gemini-3.5-flash-lite",
        api_key: str | None = None,
        min_interval_sec: float = 4.5,
        max_retries: int = 4,
    ) -> None:
        resolved_key = api_key or os.getenv("GEMINI_API_KEY")
        self.client = genai.Client(api_key=resolved_key) if resolved_key else genai.Client()
        self.model = model
        self.min_interval_sec = max(0.0, float(min_interval_sec))
        self.max_retries = max(1, int(max_retries))
        self._last_call_ts: float = 0.0

    def _pace_before_call(self) -> None:
        if self.min_interval_sec <= 0:
            return
        now = time.monotonic()
        elapsed = now - self._last_call_ts
        if self._last_call_ts > 0 and elapsed < self.min_interval_sec:
            time.sleep(self.min_interval_sec - elapsed)

    def _extract_retry_wait_sec(self, err_text: str, attempt: int) -> float:
        match = re.search(r"retry\s+in\s+([0-9]+(?:\.[0-9]+)?)s", err_text, re.IGNORECASE)
        if match:
            return min(90.0, float(match.group(1)) + 2.0)
        return min(60.0, 8.0 * (2 ** attempt))

    def evaluate(self, profile: CreatorRawProfile) -> CreatorEvaluation:
        prompt = f"""
Avalie o seguinte criador capturado do TikTok Shop Find Creators:

- Handle: @{profile.handle}
- Nome de exibição: {profile.display_name or "não informado"}
- Nível: {profile.level or "não informado"}
- Categorias: {", ".join(profile.categories) if profile.categories else "não informado"}
- Seguidores: {profile.followers_count if profile.followers_count is not None else "não informado"}
- Resumo da audiência: {profile.audience_summary or "não informado"}
- Taxa de engajamento (%): {profile.engagement_rate if profile.engagement_rate is not None else "não informado"}
- GMV / vendas brutas exibidas: {profile.gmv_raw or "não informado"}
- Selos / badges: {", ".join(profile.badges) if profile.badges else "nenhum"}
- Contexto / notas adicionais: {profile.bio_or_notes or "nenhum"}
"""
        last_exc: Exception | None = None

        for attempt in range(self.max_retries):
            self._pace_before_call()
            self._last_call_ts = time.monotonic()
            try:
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        response_mime_type="application/json",
                        response_schema=CreatorEvaluation,
                        temperature=0.2,
                    ),
                )

                if response.parsed and isinstance(response.parsed, CreatorEvaluation):
                    parsed = response.parsed
                    parsed.handle = profile.handle
                    if not parsed.approved:
                        parsed.tier = CreatorTier.REJECTED
                        parsed.outreach_message = None
                    return parsed

                raise RuntimeError(f"Falha ao obter resposta estruturada válida para @{profile.handle}.")

            except Exception as exc:
                last_exc = exc
                err_str = str(exc)
                is_retryable = ("429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "503" in err_str or "UNAVAILABLE" in err_str)
                if is_retryable and attempt < self.max_retries - 1:
                    wait_sec = self._extract_retry_wait_sec(err_str, attempt)
                    print(f"[RETRY] @{profile.handle} encontrou limite/instabilidade ({err_str[:80]}...). Aguardando {wait_sec:.1f}s...")
                    time.sleep(wait_sec)
                    continue
                raise

        assert last_exc is not None
        raise last_exc
