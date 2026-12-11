from pydantic import BaseModel, Field


class FAQItem(BaseModel):
    question: str = Field(..., description="Pergunta real e direta feita por tutores de cães ou gatos.")
    answer: str = Field(..., description="Resposta clara, útil e objetiva, sem enrolação.")


class BlogPostDraft(BaseModel):
    seo_title: str = Field(
        ...,
        min_length=25,
        max_length=75,
        description="Título principal focado em intenção de busca e clareza, evitando clickbait exagerado.",
    )
    slug: str = Field(
        ...,
        description="Slug em minúsculas separado por hífens, sem acentos ou caracteres especiais.",
    )
    meta_description: str = Field(
        ...,
        min_length=70,
        max_length=165,
        description="Resumo persuasivo e informativo para snippet de busca.",
    )
    excerpt: str = Field(
        ...,
        description="Resumo curto de 2 a 3 frases para abertura ou listagem do post.",
    )
    content_html: str = Field(
        ...,
        description=(
            "Artigo completo em HTML limpo usando apenas tags semânticas como <h2>, <h3>, <p>, "
            "<ul>, <ol>, <li>, <strong> e <em>. Escreva em português natural, com profundidade prática, "
            "exemplos reais e sem clichês genéricos de IA."
        ),
    )
    faq: list[FAQItem] = Field(
        default_factory=list,
        description="3 a 5 perguntas frequentes relevantes ao tema para enriquecer o artigo.",
    )
    suggested_categories: list[str] = Field(
        default_factory=list,
        description="1 a 3 categorias sugeridas para o WordPress.",
    )
    suggested_tags: list[str] = Field(
        default_factory=list,
        description="3 a 6 palavras-chave/tags relacionadas ao tema.",
    )
    featured_image_alt: str = Field(
        ...,
        min_length=20,
        max_length=160,
        description="Texto alternativo em português da foto de capa, descritivo e sem clickbait.",
    )
    featured_image_prompt: str = Field(
        ...,
        min_length=40,
        max_length=800,
        description=(
            "Prompt em inglês para uma foto realista de capa, sem texto, logotipo ou marca d'água na imagem."
        ),
    )