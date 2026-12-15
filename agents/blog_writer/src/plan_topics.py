import argparse
import csv
import os
import re
from pathlib import Path
from urllib.parse import urljoin

import requests
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from agents.blog_writer.src.product_catalog import format_catalog_for_prompt

load_dotenv(override=True)

DEFAULT_MODEL = "gemini-3.5-flash-lite"

INFO_PATTERN = re.compile(
    r"\b(?:como|pode|faz mal|benef[ií]cios|o que|por que|porque|quant[oa]s?|dicas?|cuidado|natural|petisco|ossinho|traqueia|orelha|mordedor|adestramento|higiene|banho|alimenta[cç][aã]o|fruta|verdura|casca|osso|miando|chorando|mordendo|lambendo|vomitando|diarreia|pulga|carrapato|babando|espirrando|filhote|sintoma|exame|alta|alto|tratamento|preven[cç][aã]o|intoxica[cç][aã]o)\b",
    re.IGNORECASE,
)

EXCLUDED_BRANDS = re.compile(
    r"\b(?:petz|cobasi|petlove|royal canin|premier|golden|whiskas|friskies|bravecto|nexgard|simparic|seresto|furminator|pipicat|gran plus|pro plan)\b",
    re.IGNORECASE,
)

COMMERCIAL_INTENT_PATTERN = re.compile(
    r"\b(?:pre[çc]o|valor|comprar|quanto custa|quanto vale|quanto [ée]|ado[çc][ãa]o|adote|loja)\b",
    re.IGNORECASE,
)


class PlannedTopic(BaseModel):
    topic: str = Field(
        ...,
        description="Título base ou tema claro e informativo para artigo de blog em português do Brasil.",
    )
    target_keyword: str = Field(
        ...,
        description="Palavra-chave principal exata (extraída preferencialmente da lista de oportunidades fornecida).",
    )
    secondary_keywords: list[str] = Field(
        default_factory=list,
        description="Lista de 2 a 4 palavras-chave secundárias reais e relacionadas ao tema.",
    )


class TopicBatchPlan(BaseModel):
    items: list[PlannedTopic] = Field(
        ...,
        description="Lista de pautas de SEO únicas, sem canibalização e bem diversificadas.",
    )


def _get_genai_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY is missing. Set it in your .env file before running plan_topics."
        )
    return genai.Client(api_key=api_key)


def _load_existing_topics_from_csv(path: Path) -> list[str]:
    if not path.exists():
        return []
    seen: list[str] = []
    seen_lower: set[str] = set()
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(f, dialect=dialect)
        if not reader.fieldnames:
            return []
        norm = {name.strip().lower(): name for name in reader.fieldnames if name}
        topic_col = norm.get("topic")
        kw_col = norm.get("target_keyword")
        for row in reader:
            for col in (topic_col, kw_col):
                if not col:
                    continue
                val = re.sub(r"<[^>]+>", "", (row.get(col) or "")).strip()
                if val and val.lower() not in seen_lower:
                    seen_lower.add(val.lower())
                    seen.append(val)
    return seen


def _load_wordpress_existing_items(limit: int = 100) -> list[str]:
    """Fetch existing titles and slugs from WordPress (publish, future, draft) if WP env vars exist."""
    wp_url = (os.getenv("WP_URL") or "").strip().rstrip("/")
    wp_user = (os.getenv("WP_USER") or "").strip()
    wp_app_password = (os.getenv("WP_APP_PASSWORD") or "").strip()
    if not wp_url or not wp_user or not wp_app_password:
        return []

    endpoint = urljoin(f"{wp_url}/", "wp-json/wp/v2/posts")
    auth = (wp_user, wp_app_password)
    existing: list[str] = []
    seen_lower: set[str] = set()

    try:
        resp = requests.get(
            endpoint,
            auth=auth,
            params={
                "status": "publish,future,draft",
                "per_page": limit,
                "_fields": "id,title,slug,status",
            },
            timeout=15,
        )
        resp.raise_for_status()
        posts = resp.json()
        if isinstance(posts, list):
            for p in posts:
                raw_title = ""
                if isinstance(p.get("title"), dict):
                    raw_title = p["title"].get("rendered") or ""
                clean_title = re.sub(r"<[^>]+>", "", raw_title).strip()
                slug = (p.get("slug") or "").strip().replace("-", " ")
                for candidate in (clean_title, slug):
                    if candidate and candidate.lower() not in seen_lower:
                        seen_lower.add(candidate.lower())
                        existing.append(candidate)
    except Exception as exc:
        print(f"[Aviso] Não foi possível consultar posts existentes no WordPress: {exc}")

    return existing


def _parse_int(val: object) -> int:
    if val is None:
        return 0
    s = str(val).strip()
    if not s or s in ("—", "-"):
        return 0
    s = re.sub(r"[^\d]", "", s)
    return int(s) if s else 0


def _parse_float(val: object, default: float = 0.0) -> float:
    if val is None:
        return default
    s = str(val).strip().replace("%", "").replace(",", ".")
    if not s or s in ("—", "-", "∞"):
        return default
    try:
        return float(s)
    except ValueError:
        return default


def _parse_growth_pct(val: object) -> float:
    if val is None:
        return 0.0
    s = str(val).strip()
    if not s or s == "∞":
        return 0.0
    sign = -1.0 if s.startswith("-") else 1.0
    s_clean = s.lstrip("+-").replace("%", "").replace(",", ".").strip()
    try:
        return sign * float(s_clean)
    except ValueError:
        return 0.0


def load_ads_opportunities(csv_path_str: str, max_rows: int = 80) -> list[dict[str, str]]:
    csv_path = Path(csv_path_str)
    if not csv_path.exists():
        raise FileNotFoundError(f"Arquivo CSV do Google Ads não encontrado: {csv_path}")

    with csv_path.open("r", encoding="utf-16", newline="") as f:
        lines = f.readlines()

    header_idx = None
    for i, line in enumerate(lines):
        if "\t" in line and "Keyword" in line and ("Avg. monthly searches" in line or "Currency" in line):
            header_idx = i
            break

    if header_idx is None:
        raise ValueError("Não foi possível localizar o cabeçalho da tabela no CSV do Google Ads.")

    reader = csv.DictReader(lines[header_idx:], delimiter="\t")
    opportunities: list[dict[str, str]] = []

    for row in reader:
        kw = (row.get("Keyword") or "").strip()
        if not kw or EXCLUDED_BRANDS.search(kw):
            continue

        searches = _parse_int(row.get("Avg. monthly searches"))
        comp = (row.get("Competition") or "").strip()
        comp_idx = _parse_float(row.get("Competition (indexed value)"), default=50.0)
        growth_3m = _parse_growth_pct(row.get("Mudança em três meses"))
        growth_yoy = _parse_growth_pct(row.get("Mudança YoY"))

        if searches < 500 or comp not in ("Baixo", "Médio"):
            continue
        if not INFO_PATTERN.search(kw):
            continue

        has_growth = growth_3m > 0 or growth_yoy > 0
        score = searches + (2000.0 if has_growth else 0.0) - (comp_idx * 5.0)
        opportunities.append(
            {
                "keyword": kw,
                "volume": str(searches),
                "competition": comp,
                "growth_3m": f"{growth_3m:g}%",
                "growth_yoy": f"{growth_yoy:g}%",
                "score": f"{score:.1f}",
            }
        )

    opportunities.sort(key=lambda x: float(x["score"]), reverse=True)
    return opportunities[:max_rows]


def _load_existing_gsc_page_terms(pages_csv_str: str) -> set[str]:
    p_path = Path(pages_csv_str)
    if not p_path.exists():
        return set()
    terms: set[str] = set()
    with p_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            return terms
        norm = {name.strip().lower(): name for name in reader.fieldnames if name}
        page_col = norm.get("páginas principais") or norm.get("paginas principais") or norm.get("top pages")
        if not page_col:
            return terms
        for row in reader:
            url = (row.get(page_col) or "").strip().lower()
            if "/wp-content/" in url or "/product/" in url:
                continue
            slug_part = url.rstrip("/").split("/")[-1]
            slug_words = [w for w in slug_part.split("-") if len(w) >= 4]
            for w in slug_words:
                terms.add(w)
    return terms


def load_gsc_opportunities(
    gsc_csv_str: str,
    pages_csv_str: str = "",
    max_rows: int = 80,
) -> list[dict[str, str]]:
    gsc_path = Path(gsc_csv_str)
    if not gsc_path.exists():
        raise FileNotFoundError(f"Arquivo CSV de consultas do Search Console não encontrado: {gsc_path}")

    existing_page_words = _load_existing_gsc_page_terms(pages_csv_str) if pages_csv_str else set()

    with gsc_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV do Search Console vazio ou sem cabeçalho.")
        norm = {name.strip().lower(): name for name in reader.fieldnames if name}
        query_col = norm.get("top consultas") or norm.get("consultas principais") or norm.get("top queries")
        clicks_col = norm.get("cliques") or norm.get("clicks")
        impr_col = norm.get("impressões") or norm.get("impressoes") or norm.get("impressions")
        pos_col = norm.get("posição") or norm.get("posicao") or norm.get("position")

        if not query_col or not impr_col:
            raise ValueError(f"Colunas esperadas não encontradas no CSV do GSC. Encontradas: {list(norm.keys())}")

        candidates: list[dict[str, str]] = []
        for row in reader:
            q = (row.get(query_col) or "").strip()
            if not q or EXCLUDED_BRANDS.search(q) or COMMERCIAL_INTENT_PATTERN.search(q):
                continue

            impr = _parse_int(row.get(impr_col))
            clicks = _parse_int(row.get(clicks_col)) if clicks_col else 0
            pos = _parse_float(row.get(pos_col), default=50.0) if pos_col else 50.0

            if impr < 150:
                continue

            q_words = [w.lower() for w in re.findall(r"[a-zà-ú0-9]+", q) if len(w) >= 4]
            already_covered = bool(q_words) and all(w in existing_page_words for w in q_words)

            # Prioriza boas impressões e posições de oportunidade (2 a 20), penalizando o que já tem cobertura direta
            pos_bonus = 1500.0 if 2.0 <= pos <= 20.0 else 0.0
            coverage_penalty = 2500.0 if already_covered else 0.0
            score = impr + pos_bonus - coverage_penalty

            candidates.append(
                {
                    "keyword": q,
                    "impressions": str(impr),
                    "clicks": str(clicks),
                    "position": f"{pos:.1f}",
                    "covered_page": "sim" if already_covered else "não",
                    "score": f"{score:.1f}",
                }
            )

    candidates.sort(key=lambda x: float(x["score"]), reverse=True)
    return candidates[:max_rows]


def _format_opportunities_for_prompt(opportunities: list[dict[str, str]], source_label: str) -> str:
    lines = [f"Oportunidades de busca ({source_label}):"]
    for item in opportunities:
        if source_label == "google_ads":
            lines.append(
                f"- kw: '{item['keyword']}' | buscas/mês: {item['volume']} | concorrência: {item['competition']} "
                f"| var 3m: {item['growth_3m']} | var YoY: {item['growth_yoy']}"
            )
        else:
            lines.append(
                f"- consulta: '{item['keyword']}' | impressões: {item['impressions']} | cliques: {item['clicks']} "
                f"| posição média: {item['position']} | já coberta em página: {item['covered_page']}"
            )
    return "\n".join(lines)


def generate_topic_plan(
    count: int,
    audience: str,
    focus: str,
    existing_items: list[str],
    opportunities_text: str,
    model: str = DEFAULT_MODEL,
) -> list[PlannedTopic]:
    client = _get_genai_client()
    catalog_summary = format_catalog_for_prompt()

    existing_block = (
        "\n".join(f"- {t}" for t in existing_items[:120])
        if existing_items
        else "- Nenhum item prévio encontrado."
    )
    focus_line = f"Foco temático adicional: {focus}" if focus.strip() else "Foco temático adicional: nenhum específico (diversificar bem)."

    system_instruction = (
        "Você é um estrategista de SEO e conteúdo editorial para o blog 'Amor de Pitucos' "
        "(amordepitucos.com.br), focado em educação, saúde preventiva, bem-estar e alimentação natural "
        "para pets no Brasil, com linguagem segura para Google AdSense.\n"
        "Regras:\n"
        "1. Gere exatamente o número solicitado de pautas únicas e sem canibalização entre si.\n"
        "2. Não repita temas, títulos, slugs ou assuntos já presentes na lista de conteúdos existentes no WordPress ou no lote atual.\n"
        "3. Priorize consultas informativas, dúvidas reais de tutores e oportunidades onde o site já tem tração ou pode ganhar espaço orgânico.\n"
        "4. Evite promessas médicas milagrosas ou apelo comercial agressivo; mantenha tom informativo e confiável.\n"
        "5. Cada item deve ter 'topic', 'target_keyword' e de 2 a 4 'secondary_keywords'."
    )

    user_prompt = (
        f"Quantidade de pautas a gerar: {count}\n"
        f"Público-alvo: {audience}\n"
        f"{focus_line}\n\n"
        f"Conteúdos já existentes no WordPress / lote atual (NÃO repetir):\n{existing_block}\n\n"
        f"{opportunities_text}\n\n"
        f"Catálogo de referência da loja (apenas para contexto editorial quando fizer sentido):\n{catalog_summary}"
    )

    response = client.models.generate_content(
        model=model,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=TopicBatchPlan,
            temperature=0.6,
        ),
    )

    parsed = TopicBatchPlan.model_validate_json(response.text or "{}")
    return parsed.items[:count]


def save_plan_csv(output_path_str: str, items: list[PlannedTopic], append: bool = False) -> Path:
    out_path = Path(output_path_str)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["topic", "target_keyword", "secondary_keywords"]

    file_exists = out_path.exists() and out_path.stat().st_size > 0
    mode = "a" if append else "w"
    with out_path.open(mode, encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not append or not file_exists:
            writer.writeheader()
        for item in items:
            writer.writerow(
                {
                    "topic": item.topic,
                    "target_keyword": item.target_keyword,
                    "secondary_keywords": ", ".join(item.secondary_keywords),
                }
            )
    return out_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera pautas de blog com Gemini a partir de CSVs do Google Ads ou Google Search Console, evitando repetição com o WordPress."
    )
    parser.add_argument("--ads-csv", type=str, default="", help="Caminho para CSV exportado do Google Ads Keyword Planner")
    parser.add_argument("--gsc-csv", type=str, default="", help="Caminho para CSV de consultas (Consultas.csv) do Search Console")
    parser.add_argument("--pages-csv", type=str, default="", help="Caminho opcional para CSV de páginas (Páginas.csv) do Search Console")
    parser.add_argument("--audience", type=str, default="cães e gatos", help="Público-alvo das pautas")
    parser.add_argument("--focus", type=str, default="", help="Direcionamento temático opcional")
    parser.add_argument("--count", type=int, default=10, help="Número de pautas a gerar")
    parser.add_argument("--output", type=str, default="agents/blog_writer/data/pautas_lote.csv", help="CSV de saída das pautas")
    parser.add_argument("--avoid-csv", type=str, default="", help="CSV opcional para evitar repetição dentro de um lote em andamento")
    parser.add_argument("--append", action="store_true", help="Acrescenta ao CSV de saída em vez de sobrescrever")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL, help="Modelo Gemini a utilizar")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if not args.ads_csv and not args.gsc_csv:
        raise ValueError("Informe --ads-csv ou --gsc-csv para gerar as pautas.")

    if args.ads_csv:
        opps = load_ads_opportunities(args.ads_csv)
        source_label = "google_ads"
        print(f"Carregadas {len(opps)} oportunidades filtradas do Google Ads Keyword Planner.")
    else:
        opps = load_gsc_opportunities(args.gsc_csv, pages_csv_str=args.pages_csv)
        source_label = "google_search_console"
        print(f"Carregadas {len(opps)} oportunidades filtradas do Google Search Console.")

    wp_existing = _load_wordpress_existing_items(limit=100)
    local_existing: list[str] = []
    if args.avoid_csv:
        local_existing.extend(_load_existing_topics_from_csv(Path(args.avoid_csv)))
    if args.append:
        local_existing.extend(_load_existing_topics_from_csv(Path(args.output)))

    combined_existing: list[str] = []
    seen_lower: set[str] = set()
    for entry in wp_existing + local_existing:
        low = entry.lower()
        if low not in seen_lower:
            seen_lower.add(low)
            combined_existing.append(entry)

    print(
        f"Base de não-repetição: {len(wp_existing)} item(ns) do WordPress + {len(local_existing)} item(ns) de CSV local."
    )
    print(f"Gerando {args.count} pauta(s) para '{args.audience}' com {args.model}...")

    opp_text = _format_opportunities_for_prompt(opps, source_label)
    items = generate_topic_plan(
        count=args.count,
        audience=args.audience,
        focus=args.focus,
        existing_items=combined_existing,
        opportunities_text=opp_text,
        model=args.model,
    )

    out_path = save_plan_csv(args.output, items, append=args.append)
    print(f"Concluído! {len(items)} pauta(s) salva(s) em: {out_path}")
    for i, item in enumerate(items, start=1):
        print(f"{i}. {item.topic}  [kw: {item.target_keyword}]")


if __name__ == "__main__":
    main()