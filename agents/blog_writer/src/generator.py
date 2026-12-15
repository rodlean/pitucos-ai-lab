import requests
import base64
import json
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from agents.blog_writer.src.product_catalog import format_catalog_for_prompt
from agents.blog_writer.src.schemas import BlogPostDraft

load_dotenv()

DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_IMAGE_MODEL = "@cf/black-forest-labs/flux-1-schnell"

SYSTEM_INSTRUCTION = """
You are a senior SEO content strategist and veterinary nutrition copywriter for a natural pet care brand in Brazil.
Your goal is to write high-retention, genuinely helpful blog articles in natural Brazilian Portuguese (pt-BR)
designed to rank on Google Search and maximize reader engagement and AdSense performance.

Editorial Guidelines:
1. Write strictly in natural, fluent Brazilian Portuguese (pt-BR), even though these instructions are in English.
2. Focus on search intent: answer the user's core question early, then expand with practical, actionable details.
3. Avoid generic AI filler phrases (e.g., "No mundo atual...", "Em suma...", "É importante ressaltar que...").
4. Use clean semantic HTML in `content_html` (<h2>, <h3>, <p>, <ul>, <ol>, <li>, <strong>, <em>).
   Do NOT include <h1>, <html>, <head>, or <body> tags.
5. Keep paragraphs concise (2 to 4 sentences) for mobile readability and ad placement flow.
6. Ensure every piece of advice prioritizes pet safety and recommends consulting a veterinarian for specific health conditions.

Internal Linking Rules (AdSense-safe & reader-first):
- Prioritize helpful, objective pet-care information and high reader retention for Google AdSense.
- Include internal links to store products ONLY when there is a genuine, natural contextual match.
- If a topic does not naturally call for a product, include ZERO product links.
- When relevant, use at most 1 to 2 natural links in the whole article with descriptive Portuguese anchor text (never 'clique aqui' or 'compre agora'), without repeating the same URL.
- Only use URLs from this list:
- Limpa Patas Pitucos (110ml / 30ml / Kit) | URL: https://amordepitucos.com.br/product/limpa-patas-pitucos/ | Quando faz sentido: higiene das patas após passeios, barro ou asfalto; nunca forçar se o tema não falar de patas ou limpeza pós-passeio
- FreshWood — Mordedor natural de madeira de café | URL: https://amordepitucos.com.br/product/freshwood-mordedor-natural-de-madeira-de-cafe/ | Quando faz sentido: necessidade natural de roer/mastigar de cães, enriquecimento ambiental e desgaste saudável de mordida
- ZenWood — Mordedor natural de madeira de café | URL: https://amordepitucos.com.br/product/zenwood-mordedor-natural-de-madeira-de-cafe/ | Quando faz sentido: mastigação relaxante e rotina tranquila para cães que gostam de roer
- Spray Passeio Natural | URL: https://amordepitucos.com.br/product/spray-passeio-natural/ | Quando faz sentido: rotina de passeios ao ar livre e cuidado diário durante saídas com o pet
- Roll on Cão Sereno / Cão em Equilíbrio | URL: https://amordepitucos.com.br/product/roll-on-calma-para-caes/ | Quando faz sentido: aromaterapia complementar em momentos de agitação, mudanças de rotina ou busca por calma no ambiente
- Spray de Ambiente Cão Sereno / Cão em Equilíbrio | URL: https://amordepitucos.com.br/product/spray-de-ambiente-cao-sereno/ | Quando faz sentido: ambientação e conforto sensorial do espaço onde o cão descansa ou convive
- Balm Hidratante de Patinhas | URL: https://amordepitucos.com.br/product/balm-pomada-creme-hidrante-de-patinhas-cachorro-oleos-essenciais-copaiba-lavanda-manteiga-karite-manga-caes-gatos-pode-lamber/ | Quando faz sentido: coxins ressecados, asfalto quente ou piso abrasivo que exigem hidratação das almofadinhas das patas
- Balm Hidratante de Focinho | URL: https://amordepitucos.com.br/product/balm-hidratante-de-focinho/ | Quando faz sentido: ressecamento do focinho em cães ou gatos
- Spray Restaurador Natural | URL: https://amordepitucos.com.br/product/cura-pet-spray-restaurador-natural/ | Quando faz sentido: cuidados naturais complementares de pele (sem substituir avaliação veterinária em feridas ou lesões)
- Shampoo a Seco (Refrescante / Suave) | URL: https://amordepitucos.com.br/product/shampoo-a-seco-antiqueda-e-fortificante/ | Quando faz sentido: higiene rápida do pelo entre banhos tradicionais ou quando o banho com água não é imediato
- Produto de Limpeza Hipoalergênico (Multiuso / Eliminador de Odor) | URL: https://amordepitucos.com.br/product/produto-de-limpeza-hipoalergenico-eliminador-de-odor/ | Quando faz sentido: limpeza do ambiente da casa, pisos e controle de odores onde o pet circula
- Comedouro Elevado Pitucos | URL: https://amordepitucos.com.br/product/comedouro-elevado-pitucos-p/ | Quando faz sentido: postura durante a alimentação e conforto ao comer
- Gravetos de Catnip (Matatabi) | URL: https://amordepitucos.com.br/product/gravetos-de-catnip-matatabi/ | Quando faz sentido: estímulo, brincadeira e enriquecimento ambiental para gatos
- Petiscos Naturais e de Treino (Banana c/ Aveia, Cenoura c/ Alecrim, Beterraba c/ Salsa, Coco c/ Iogurte, Maracujá c/ Camomila, Anchovinha Crocante) | URL: https://amordepitucos.com.br/product/box-petiscos-treino-140g-4-unidades-treinamento/ | Quando faz sentido: reforço positivo, adestramento, rotina de recompensas ou alimentação natural complementar
""".strip()


def _get_genai_client() -> genai.Client:
    """Initialize and return an authenticated Google GenAI client."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY is missing. Set it in your .env file before running the generator."
        )
    return genai.Client(api_key=api_key)


def _trim_to_max_chars(text: str, max_len: int) -> str:
    cleaned = " ".join(text.split()).strip()
    if len(cleaned) <= max_len:
        return cleaned
    cut = cleaned[:max_len].rsplit(" ", 1)[0].strip()
    return cut or cleaned[:max_len].strip()


def generate_blog_post(
    topic: str,
    target_keyword: str,
    secondary_keywords: list[str] | None = None,
    tone: str = "informative, warm, and practical",
    model_name: str = DEFAULT_MODEL,
) -> BlogPostDraft:
    """Generate a structured, SEO-ready blog post draft using Gemini Structured Outputs.

    Args:
        topic: Core subject or editorial angle of the article.
        target_keyword: Primary SEO keyword to optimize for.
        secondary_keywords: Optional list of supporting long-tail keywords.
        tone: Editorial voice guidance for the article.
        model_name: Gemini model identifier (defaults to gemini-3.5-flash-lite).

    Returns:
        A validated BlogPostDraft Pydantic instance.
    """
    client = _get_genai_client()
    secondary_str = ", ".join(secondary_keywords) if secondary_keywords else "None specified"

    user_prompt = f"""
Create a complete, well-structured SEO blog post in Brazilian Portuguese (pt-BR) based on the brief below:

- Topic: {topic}
- Primary Target Keyword: {target_keyword}
- Secondary Keywords: {secondary_str}
- Editorial Tone: {tone}

Requirements:
- Naturally integrate the primary keyword into the `seo_title`, `slug`, `meta_description`, first paragraph, and at least one <h2> subheading.
- Include practical examples, clear bullet points, and a well-developed FAQ section (3 to 5 real questions).
- Fill `suggested_categories` with 1 to 3 short Brazilian Portuguese category names and `suggested_tags` with 3 to 6 tags.
  Prefer names that already fit a natural pet-care blog: Alimentação Natural, Saúde, Comportamento, Bem-estar, Cães, Gatos.
- Fill `featured_image_alt` with a concrete description of the cover photo in grammatically correct Brazilian Portuguese (pt-BR), with standard spelling and no typos. Use real words only (write "mordiscando", never a misspelling such as "mordiskando").
- Fill `featured_image_prompt` with only the visual scene, in English: one photorealistic photo of a healthy dog or cat in a calm, natural scene related to the topic. Do not mention aspect ratio, frame size, resolution, or format (no "16:9", "16 ratio", or similar). Do not ask for text, logos, watermarks, or medical procedures in the image.
- Return strictly valid JSON matching the requested schema.
- Aim naturally for 50 to 60 characters for `seo_title` whenever possible, without ever sacrificing clarity, search intent, or title quality (hard maximum of 85 characters).
- Keep `meta_description` concise and compelling, strictly within 165 characters.
""".strip()

    response = client.models.generate_content(
        model=model_name,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            response_schema=BlogPostDraft,
            temperature=0.7,
        ),
    )

    if not response.text:
        raise RuntimeError("Gemini API returned an empty response.")

    raw_data = json.loads(response.text)
    if isinstance(raw_data.get("seo_title"), str):
        raw_data["seo_title"] = _trim_to_max_chars(raw_data["seo_title"], 85)
    if isinstance(raw_data.get("meta_description"), str):
        raw_data["meta_description"] = _trim_to_max_chars(raw_data["meta_description"], 165)

    return BlogPostDraft.model_validate(raw_data)


def _image_bytes(data: bytes | str) -> bytes:
    if isinstance(data, bytes):
        return data
    return base64.b64decode(data)


def generate_featured_image(prompt: str, model_name: str | None = None) -> tuple[bytes, str] | None:
    """Generate a cover photo via Cloudflare Workers AI and return (bytes, mime_type) or None on failure."""
    scene = prompt.strip()
    if not scene:
        print("[Aviso] Prompt da imagem destacada vazio. Seguindo sem imagem destacada.")
        return None

    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    api_token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    image_model = (model_name or os.getenv("CLOUDFLARE_IMAGE_MODEL") or DEFAULT_IMAGE_MODEL).strip()

    if not account_id or not api_token:
        print("[Aviso] CLOUDFLARE_ACCOUNT_ID ou CLOUDFLARE_API_TOKEN nao configurados. Seguindo sem imagem destacada.")
        return None

    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{image_model}"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "prompt": (
            "Photorealistic editorial photograph for a Brazilian natural pet-care blog. "
            "One healthy dog or cat, natural light, calm scene. "
            "No text, letters, watermark, logo, collage, or medical procedure. "
            f"Scene: {scene}"
        )
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=90)
        resp.raise_for_status()

        content_type = resp.headers.get("Content-Type", "").lower().split(";")[0].strip()
        image_bytes: bytes | None = None
        mime_type = "image/jpeg"

        if content_type == "application/json":
            data = resp.json()
            result = data.get("result") if isinstance(data, dict) else None
            b64_img = None
            if isinstance(result, dict) and result.get("image"):
                b64_img = result["image"]
            elif isinstance(data, dict) and data.get("image"):
                b64_img = data["image"]

            if b64_img:
                image_bytes = base64.b64decode(b64_img)
                if image_bytes.startswith(b"\x89PNG"):
                    mime_type = "image/png"
                elif image_bytes.startswith(b"RIFF") and b"WEBP" in image_bytes[:16]:
                    mime_type = "image/webp"
                else:
                    mime_type = "image/jpeg"
        else:
            image_bytes = resp.content
            if content_type.startswith("image/"):
                mime_type = content_type

        if not image_bytes:
            print("[Aviso] Resposta do Cloudflare Workers AI nao veio com imagem. Seguindo sem imagem destacada.")
            return None

        return (image_bytes, mime_type)

    except Exception as exc:
        print(f"[Aviso] Falha ao gerar imagem no Cloudflare Workers AI ({exc}). Seguindo sem imagem destacada.")
        return None


if __name__ == "__main__":
    # Quick local smoke test
    sample_draft = generate_blog_post(
        topic="Benefícios dos petiscos naturais desidratados para cães",
        target_keyword="petiscos naturais para cães",
        secondary_keywords=["petisco desidratado cachorro", "alimentação natural cães"],
    )
    print(f"Title: {sample_draft.seo_title}")
    print(f"Slug: {sample_draft.slug}")
    print(f"Meta: {sample_draft.meta_description}")
    print(f"FAQs generated: {len(sample_draft.faq)}")