import argparse

from agents.blog_writer.src.generator import generate_blog_post, generate_featured_image
from agents.blog_writer.src.wp_client import create_draft_post


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments for blog post generation."""
    parser = argparse.ArgumentParser(
        description="Gera um artigo otimizado para SEO com Gemini e envia como rascunho ao WordPress."
    )
    parser.add_argument(
        "--topic",
        type=str,
        help="Tema ou título base do artigo (ex.: 'Benefícios da traqueia bovina para cães')",
    )
    parser.add_argument(
        "--keyword",
        type=str,
        help="Palavra-chave principal de foco (target keyword)",
    )
    parser.add_argument(
        "--secondary",
        type=str,
        default="",
        help="Palavras-chave secundárias separadas por vírgula",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Gera e exibe o rascunho no terminal sem enviar para o WordPress",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    topic = (args.topic or input("Tema do artigo: ")).strip()
    target_keyword = (args.keyword or input("Palavra-chave principal: ")).strip()
    secondary_raw = args.secondary or input(
        "Palavras-chave secundárias (separadas por vírgula, opcional): "
    )
    secondary_keywords = [kw.strip() for kw in secondary_raw.split(",") if kw.strip()]

    if not topic or not target_keyword:
        raise ValueError("O tema e a palavra-chave principal são obrigatórios.")

    print(f"\n[1/3] Gerando artigo com Gemini sobre: '{topic}'...")
    draft = generate_blog_post(
        topic=topic,
        target_keyword=target_keyword,
        secondary_keywords=secondary_keywords,
    )

    print(f"Título SEO: {draft.seo_title}")
    print(f"Slug: {draft.slug}")
    print(f"Meta Description: {draft.meta_description}")
    print(f"FAQs geradas: {len(draft.faq)}")
    print(f"Categorias sugeridas: {', '.join(draft.suggested_categories) or '(nenhuma)'}")
    print(f"Tags sugeridas: {', '.join(draft.suggested_tags) or '(nenhuma)'}")
    print(f"Alt da imagem: {draft.featured_image_alt}")
    print(f"Prompt da imagem: {draft.featured_image_prompt}")

    if args.dry_run:
        print("\n[Modo --dry-run] Rascunho não enviado ao WordPress e imagem não gerada.")
        return

    print("\n[2/3] Gerando imagem destacada...")
    featured_image = generate_featured_image(draft.featured_image_prompt)

    print("\n[3/3] Enviando rascunho para o WordPress...")
    created = create_draft_post(draft, status="draft", featured_image=featured_image)
    print(
        "Sucesso! Rascunho criado no WordPress — "
        f"ID: {created.get('id')} | Link: {created.get('link')} | "
        f"Categorias: {created.get('categories')} | Tags: {created.get('tags')} | "
        f"Imagem: {created.get('featured_media')}"
    )


if __name__ == "__main__":
    main()