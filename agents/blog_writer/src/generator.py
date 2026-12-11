import base64
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from agents.blog_writer.src.schemas import BlogPostDraft

load_dotenv()

DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_IMAGE_MODEL = "gemini-3.1-flash-image"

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
""".strip()


def _get_genai_client() -> genai.Client:
    """Initialize and return an authenticated Google GenAI client."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY is missing. Set it in your .env file before running the generator."
        )
    return genai.Client(api_key=api_key)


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

    return BlogPostDraft.model_validate_json(response.text)


def _image_bytes(data: bytes | str) -> bytes:
    if isinstance(data, bytes):
        return data
    return base64.b64decode(data)


def generate_featured_image(prompt: str, model_name: str | None = None) -> tuple[bytes, str]:
    """Generate a 16:9 cover photo and return its bytes plus MIME type."""
    client = _get_genai_client()
    image_model = model_name or os.getenv("GEMINI_IMAGE_MODEL") or DEFAULT_IMAGE_MODEL
    scene = prompt.strip()
    if not scene:
        raise ValueError("O prompt da imagem destacada está vazio.")

    response = client.models.generate_content(
        model=image_model,
        contents=(
            "Photorealistic editorial photograph for a Brazilian natural pet-care blog. "
            "One healthy dog or cat, natural light, calm scene. "
            "No text, letters, watermark, logo, collage, or medical procedure. "
            f"Scene: {scene}"
        ),
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio="16:9"),
        ),
    )

    parts = []
    if response.candidates and response.candidates[0].content:
        parts = response.candidates[0].content.parts or []
    for part in parts:
        blob = part.inline_data
        if blob and blob.data:
            return _image_bytes(blob.data), blob.mime_type or "image/png"

    raise RuntimeError("Gemini não retornou uma imagem destacada.")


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