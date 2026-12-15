import html
import json
import os
import re
import unicodedata
from html import escape
from urllib.parse import urljoin

import requests
from dotenv import load_dotenv

from agents.blog_writer.src.schemas import BlogPostDraft

load_dotenv(override=True)


def _get_wp_config() -> tuple[str, str, str]:
    """Load and validate WordPress REST API credentials from environment."""
    wp_url = (os.getenv("WP_URL") or "").strip().rstrip("/")
    wp_user = (os.getenv("WP_USER") or "").strip()
    wp_app_password = (os.getenv("WP_APP_PASSWORD") or "").strip()

    missing = []
    if not wp_url:
        missing.append("WP_URL")
    if not wp_user:
        missing.append("WP_USER")
    if not wp_app_password:
        missing.append("WP_APP_PASSWORD")

    if missing:
        raise EnvironmentError(
            f"Missing WordPress environment variables: {', '.join(missing)}. "
            "Set them in your .env file before publishing."
        )

    return wp_url, wp_user, wp_app_password


def _build_full_html(draft: BlogPostDraft) -> str:
    """Combine main article HTML with a clean FAQ section."""
    parts = [draft.content_html.strip()]

    if draft.faq:
        faq_items = ["<h2>Perguntas Frequentes</h2>"]
        for item in draft.faq:
            question = escape(item.question.strip())
            answer = escape(item.answer.strip())
            faq_items.append(f"<h3>{question}</h3>\n<p>{answer}</p>")
        parts.append("\n".join(faq_items))

    return "\n\n".join(parts)


def _slugify_term(name: str) -> str:
    """Build a WordPress-like slug so existing terms are reused across accents."""
    normalized = unicodedata.normalize("NFKD", name)
    ascii_name = normalized.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.casefold()).strip("-")


def _unique_term_names(names: list[str]) -> list[str]:
    """Drop blanks and repeated names, keeping the first spelling."""
    unique: list[str] = []
    seen: set[str] = set()
    for raw in names:
        name = " ".join(raw.split())
        key = name.casefold()
        if not name or key in seen:
            continue
        seen.add(key)
        unique.append(name)
    return unique


def _wp_request(
    method: str,
    endpoint: str,
    auth: tuple[str, str],
    *,
    params: dict | None = None,
    json: dict | None = None,
) -> requests.Response:
    response = requests.request(
        method,
        endpoint,
        params=params,
        json=json,
        auth=auth,
        timeout=30,
    )
    return response


def _find_term_id(
    endpoint: str,
    name: str,
    auth: tuple[str, str],
) -> int | None:
    """Return the ID of a category or tag that already matches this name."""
    slug = _slugify_term(name)
    if slug:
        by_slug = _wp_request("GET", endpoint, auth, params={"slug": slug})
        by_slug.raise_for_status()
        matches = by_slug.json()
        if matches:
            return int(matches[0]["id"])

    by_name = _wp_request("GET", endpoint, auth, params={"search": name, "per_page": 100})
    by_name.raise_for_status()
    target = name.casefold()
    for term in by_name.json():
        if str(term.get("name", "")).strip().casefold() == target:
            return int(term["id"])
    return None


def _create_term(endpoint: str, name: str, auth: tuple[str, str]) -> int:
    """Create a taxonomy term, reusing it when WordPress reports it already exists."""
    response = _wp_request("POST", endpoint, auth, json={"name": name})
    if response.status_code == 400:
        body = response.json()
        term_id = (body.get("data") or {}).get("term_id")
        if body.get("code") == "term_exists" and term_id:
            return int(term_id)
    response.raise_for_status()
    return int(response.json()["id"])


def _resolve_term_ids(
    wp_url: str,
    auth: tuple[str, str],
    rest_base: str,
    names: list[str],
) -> list[int]:
    """Map suggested names to WordPress IDs, creating any term that is missing."""
    label = {"categories": "categoria", "tags": "tag"}.get(rest_base, rest_base)
    endpoint = urljoin(f"{wp_url}/", f"wp-json/wp/v2/{rest_base}")
    ids: list[int] = []
    for name in _unique_term_names(names):
        term_id = _find_term_id(endpoint, name, auth)
        if term_id is None:
            term_id = _create_term(endpoint, name, auth)
            print(f"  + {label} criada: {name} (ID {term_id})")
        else:
            print(f"  = {label} existente: {name} (ID {term_id})")
        ids.append(term_id)
    return ids


def _upload_featured_image(
    wp_url: str,
    auth: tuple[str, str],
    draft: BlogPostDraft,
    image_bytes: bytes,
    mime_type: str,
) -> int:
    """Upload a cover image and store its alt text on the media item."""
    extension = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}.get(
        mime_type, "img"
    )
    filename = f"{_slugify_term(draft.slug) or 'artigo'}-capa.{extension}"
    endpoint = urljoin(f"{wp_url}/", "wp-json/wp/v2/media")
    response = requests.post(
        endpoint,
        data=image_bytes,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Type": mime_type,
        },
        auth=auth,
        timeout=60,
    )
    response.raise_for_status()
    media_id = int(response.json()["id"])

    details = _wp_request(
        "POST",
        urljoin(f"{wp_url}/", f"wp-json/wp/v2/media/{media_id}"),
        auth,
        json={
            "alt_text": draft.featured_image_alt,
            "title": draft.seo_title,
            "caption": draft.featured_image_alt,
        },
    )
    details.raise_for_status()
    print(f"  + imagem destacada enviada: {filename} (ID {media_id})")
    return media_id


def _clean_schema_text(value: str) -> str:
    """Strip HTML tags and decode entities for plain-text JSON-LD fields."""
    no_tags = re.sub(r"<[^>]+>", " ", value or "")
    unescaped = html.unescape(no_tags)
    return re.sub(r"\s+", " ", unescaped).strip()


def _build_faq_schema_script(faq_items: list) -> str:
    """Build a JSON-LD FAQPage script block from generated FAQ items."""
    main_entity = []
    for item in faq_items or []:
        question = _clean_schema_text(getattr(item, "question", "") if not isinstance(item, dict) else item.get("question", ""))
        answer = _clean_schema_text(getattr(item, "answer", "") if not isinstance(item, dict) else item.get("answer", ""))
        if question and answer:
            main_entity.append(
                {
                    "@type": "Question",
                    "name": question,
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": answer,
                    },
                }
            )

    if not main_entity:
        return ""

    schema_data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": main_entity,
    }
    json_payload = json.dumps(schema_data, ensure_ascii=False, indent=2).replace("</", "<\/")
    return f'\n<script type="application/ld+json">\n{json_payload}\n</script>'


def create_draft_post(
    draft: BlogPostDraft,
    status: str = "draft",
    featured_image: tuple[bytes, str] | None = None,
    publish_date: str | None = None,
) -> dict:
    """Create or schedule a WordPress post via REST API.

    Args:
        draft: Structured BlogPostDraft generated by Gemini.
        status: WordPress post status ('draft', 'publish', 'future', 'pending').
        featured_image: Optional cover image as (bytes, mime type).
        publish_date: Optional ISO local datetime string ('YYYY-MM-DDTHH:MM:SS') when scheduling.

    Returns:
        JSON response dictionary returned by WordPress REST API.
    """
    wp_url, wp_user, wp_app_password = _get_wp_config()
    endpoint = urljoin(f"{wp_url}/", "wp-json/wp/v2/posts")

    auth = (wp_user, wp_app_password)
    category_ids = _resolve_term_ids(wp_url, auth, "categories", draft.suggested_categories)
    tag_ids = _resolve_term_ids(wp_url, auth, "tags", draft.suggested_tags)

    effective_status = "future" if publish_date else status
    payload: dict[str, object] = {
        "title": draft.seo_title,
        "slug": draft.slug,
        "content": _build_full_html(draft),
        "excerpt": draft.meta_description,
        "status": effective_status,
    }
    if publish_date:
        payload["date"] = publish_date
    if category_ids:
        payload["categories"] = category_ids
    if tag_ids:
        payload["tags"] = tag_ids
    if featured_image:
        image_bytes, mime_type = featured_image
        payload["featured_media"] = _upload_featured_image(
            wp_url, auth, draft, image_bytes, mime_type
        )

    response = _wp_request("POST", endpoint, auth, json=payload)
    response.raise_for_status()
    return response.json()


if __name__ == "__main__":
    from agents.blog_writer.src.generator import generate_blog_post

    sample_draft = generate_blog_post(
        topic="Benefícios dos petiscos naturais desidratados para cães",
        target_keyword="petiscos naturais para cães",
        secondary_keywords=["petisco desidratado cachorro", "alimentação natural cães"],
    )
    created = create_draft_post(sample_draft, status="draft")
    print(f"Draft created! ID: {created.get('id')} | Link: {created.get('link')}")