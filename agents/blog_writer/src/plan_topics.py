import argparse
import csv
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from agents.blog_writer.src.product_catalog import format_catalog_for_prompt

load_dotenv()

DEFAULT_MODEL = "gemini-3.5-flash-lite"

INFO_PATTERN = re.compile(
    r"\b(?:como|pode|faz mal|benef[ií]cios|o que|por que|porque|quant[oa]s?|dicas?|cuidado|natural|petisco|ossinho|traqueia|orelha|mordedor|adestramento|higiene|banho|alimenta[cç][aã]o|fruta|verdura|casca|osso|miando|chorando|mordendo|lambendo|vomitando|diarreia|pulga|carrapato|babando|espirrando|filhote)\b",
    re.IGNORECASE,
)

EXCLUDED_BRANDS = re.compile(
    r"\b(?:petz|cobasi|petlove|royal canin|premier|golden|whiskas|friskies|bravecto|nexgard|simparic|seresto|furminator|pipicat|gran plus|pro plan)\b",
    re.IGNORECASE,
)


class PlannedTopic(BaseModel):
    topic: str = Field(
        ...,
        description="Título base ou tema claro e informativo para artigo de blog em português do Brasil.",
    )
    target_keyword: str = Field(
        ...,
        description="Palavra-chave principal exata (preferencialmente extraída da lista de oportunidades do Google Ads).",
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


def _load_existing_topics(paths: list[Path]) -> list[str]:
    seen: list[str] = []
    seen_lower: set[str] = set()
    for p in paths:
        if not p.exists():
            continue
        with p.open("r", encoding="utf-8-sig", newline="") as f:
            sample = f.read(4096)
            f.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;")
            except csv.Error:
                dialect = csv.excel
            reader = csv.DictReader(f, dialect=dialect)
            if not reader.fieldnames:
                continue
            norm = {name.strip().lower(): name for name in reader.fieldnames if name}
            topic_col = norm.get("topic")
            if not topic_col:
                continue
            for row in reader:
                t = (row.get(topic_col) or "").strip()
                if t and t.lower() not in seen_lower:
                    seen_lower.add(t.lower())
                    seen.append(t)
    return seen


def _parse_pct(val: str) -> float:
    clean = (val or "").strip().replace("%", "").replace(",", ".")
    if not clean or clean == "∞":
        return 0.0
    try:
        return float(clean)
    except ValueError:
        return 0.0


def load_ads_keywords(ads_csv_path: str, audience: str = "cães", top_n: int = 80) -> list[dict[str, str]]:
    """Parse Google Ads Keyword Planner CSV (UTF-16 tab-separated) and rank informational opportunities."""
    path = Path(ads_csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Arquivo do Google Ads não encontrado: {path}")

    raw_bytes = path.read_bytes()
    if raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw_bytes.decode("utf-16")
    else:
        text = raw_bytes.decode("utf-8-sig", errors="replace")

    lines = text.splitlines()
    header_idx = 0
    for idx, line in enumerate(lines[:10]):
        if line.startswith("Keyword\t") or line.startswith("Keyword,") or line.startswith("Palavra-chave"):
            header_idx = idx
            break

    delimiter = "\t" if "\t" in lines[header_idx] else ","
    reader = csv.DictReader(lines[header_idx:], delimiter=delimiter)

    aud_lower = audience.lower()
    only_dogs = ("cães" in aud_lower or "cachorro" in aud_lower) and ("gato" not in aud_lower)
    only_cats = ("gato" in aud_lower) and ("cães" not in aud_lower and "cachorro" not in aud_lower)

    candidates: list[dict[str, object]] = []
    for row in reader:
        kw = (row.get("Keyword") or row.get("Palavra-chave") or "").strip()
        if not kw or EXCLUDED_BRANDS.search(kw):
            continue
        if "perto de mim" in kw.lower() or "preço" in kw.lower():
            continue

        if only_dogs and re.search(r"\bgatos?\b|\bgatinhos?\b|\bfelinos?\b", kw, re.I) and not re.search(r"\bcachorro|\bc[aã]es|\bc[aã]o", kw, re.I):
            continue
        if only_cats and re.search(r"\bcachorro|\bc[aã]es|\bc[aã]o", kw, re.I) and not re.search(r"\bgatos?\b|\bgatinhos?\b|\bfelinos?\b", kw, re.I):
            continue

        try:
            vol = int(float((row.get("Avg. monthly searches") or "0").replace(",", ".")))
        except ValueError:
            vol = 0
        if vol < 500:
            continue

        comp_label = (row.get("Competition") or "").strip()
        if comp_label not in ("Baixo", "Médio", "Low", "Medium"):
            continue

        try:
            comp_idx = float((row.get("Competition (indexed value)") or "50").replace(",", "."))
        except ValueError:
            comp_idx = 50.0

        chg_3m = _parse_pct(row.get("Mudança em três meses") or "")
        chg_yoy = _parse_pct(row.get("Mudança YoY") or "")
        is_info = bool(INFO_PATTERN.search(kw))

        score = (
            (10000 if is_info else 0)
            + min(vol, 50000) * 0.1
            + max(chg_3m, 0) * 5
            + max(chg_yoy, 0) * 3
            - comp_idx * 20
        )
        candidates.append(
            {
                "keyword": kw,
                "volume": vol,
                "chg_3m": row.get("Mudança em três meses") or "0%",
                "chg_yoy": row.get("Mudança YoY") or "0%",
                "competition": comp_label,
                "comp_idx": int(comp_idx),
                "score": score,
            }
        )

    candidates.sort(key=lambda x: float(x["score"]), reverse=True)
    return [
        {
            "keyword": str(c["keyword"]),
            "volume": str(c["volume"]),
            "chg_3m": str(c["chg_3m"]),
            "chg_yoy": str(c["chg_yoy"]),
            "competition": str(c["competition"]),
            "comp_idx": str(c["comp_idx"]),
        }
        for c in candidates[:top_n]
    ]


def generate_topic_plan(
    count: int = 10,
    audience: str = "cães",
    focus: str = "",
    avoid_topics: list[str] | None = None,
    ads_opportunities: list[dict[str, str]] | None = None,
    model_name: str = DEFAULT_MODEL,
) -> list[PlannedTopic]:
    client = _get_genai_client()
    catalog_ref = format_catalog_for_prompt()

    avoid_block = ""
    if avoid_topics:
        formatted_avoid = "\n".join(f"- {t}" for t in avoid_topics[-60:])
        avoid_block = f"\nTemas já existentes (NÃO repita nem crie variações muito parecidas):\n{formatted_avoid}\n"

    ads_block = ""
    if ads_opportunities:
        lines = [
            f"- {item['keyword']} (vol: {item['volume']}/mês | 3m: {item['chg_3m']} | YoY: {item['chg_yoy']} | concorrência: {item['competition']} [{item['comp_idx']}/100])"
            for item in ads_opportunities
        ]
        ads_block = (
            "\nDados reais do Planejador de Palavras-chave do Google Ads (priorize estas palavras-chave de alta demanda, "
            "crescimento positivo e baixa concorrência como target_keyword e agrupe variações próximas em secondary_keywords):\n"
            + "\n".join(lines)
            + "\n"
        )

    focus_line = (
        f"Foco temático prioritário deste lote: {focus}."
        if focus
        else "Foco temático: priorize oportunidades reais de busca informativa (alimentação, saúde preventiva, comportamento e cuidados diários)."
    )

    system_instruction = (
        "Você é um estrategista de conteúdo SEO e editor-chefe do blog Amor de Pitucos (amordepitucos.com.br), "
        "especializado em bem-estar, rotina e nutrição natural para pets no Brasil.\n"
        "Regras obrigatórias:\n"
        "- Gere pautas 100% informativas, úteis e seguras para Google AdSense (evite promessas médicas milagrosas ou tom agressivo de venda).\n"
        "- Quando houver dados do Google Ads abaixo, escolha as melhores palavras-chave reais da lista como target_keyword, "
        "priorizando termos com boa busca mensal, crescimento (3m/YoY) e baixa concorrência.\n"
        "- Agrupe termos muito parecidos no mesmo artigo (um como target_keyword e os outros como secondary_keywords) para evitar canibalização de SEO.\n"
        "- Mantenha o catálogo do site apenas como contexto editorial para encaixes naturais quando fizer sentido.\n"
        f"\nCatálogo de referência do site:\n{catalog_ref}\n"
        f"{ads_block}"
        f"{avoid_block}"
    )

    user_prompt = (
        f"Gere exatamente {count} pautas inéditas de artigos de blog voltadas para tutores de {audience}.\n"
        f"{focus_line}\n"
        "Para cada pauta, informe: topic, target_keyword e 2 a 4 secondary_keywords."
    )

    response = client.models.generate_content(
        model=model_name,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=TopicBatchPlan,
            temperature=0.4,
        ),
    )

    if not response.text:
        raise RuntimeError("Gemini API returned an empty response while planning topics.")

    plan = TopicBatchPlan.model_validate_json(response.text)
    return plan.items[:count]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera automaticamente um CSV de pautas SEO para o blog Amor de Pitucos."
    )
    parser.add_argument("--count", type=int, default=10, help="Quantidade de pautas a gerar (padrão: 10)")
    parser.add_argument("--audience", type=str, default="cães", help="Público-alvo (ex.: 'cães', 'cães e gatos')")
    parser.add_argument("--focus", type=str, default="", help="Tema específico opcional")
    parser.add_argument(
        "--ads-csv",
        type=str,
        default="",
        help="Caminho opcional para o CSV exportado do Google Ads Keyword Planner",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="agents/blog_writer/data/pautas_lote.csv",
        help="Caminho do arquivo CSV de saída",
    )
    parser.add_argument("--append", action="store_true", help="Adiciona ao CSV existente sem sobrescrever")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    history_paths = [
        out_path,
        Path("agents/blog_writer/data/batch_results.csv"),
        Path("agents/blog_writer/data/pautas_exemplo.csv"),
    ]
    existing_topics = _load_existing_topics(history_paths)

    ads_opps: list[dict[str, str]] | None = None
    if args.ads_csv:
        ads_opps = load_ads_keywords(args.ads_csv, audience=args.audience, top_n=80)
        print(f"Carregadas {len(ads_opps)} oportunidades filtradas do Google Ads Keyword Planner.")

    print(f"Gerando {args.count} pauta(s) para '{args.audience}' com Gemini...")
    items = generate_topic_plan(
        count=max(1, args.count),
        audience=args.audience,
        focus=args.focus.strip(),
        avoid_topics=existing_topics,
        ads_opportunities=ads_opps,
    )

    existing_lower = {t.lower() for t in existing_topics}
    unique_items: list[PlannedTopic] = []
    for item in items:
        t_clean = item.topic.strip()
        if t_clean and t_clean.lower() not in existing_lower:
            existing_lower.add(t_clean.lower())
            unique_items.append(item)

    file_exists = out_path.exists() and out_path.stat().st_size > 0
    mode = "a" if (args.append and file_exists) else "w"

    with out_path.open(mode, encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["topic", "target_keyword", "secondary_keywords"])
        if mode == "w":
            writer.writeheader()
        for item in unique_items:
            sec_joined = "|".join(kw.strip() for kw in item.secondary_keywords if kw.strip())
            writer.writerow(
                {
                    "topic": item.topic.strip(),
                    "target_keyword": item.target_keyword.strip(),
                    "secondary_keywords": sec_joined,
                }
            )

    print(f"Concluído! {len(unique_items)} pauta(s) salva(s) em: {out_path}")
    for idx, item in enumerate(unique_items, start=1):
        print(f"  {idx:02d}. {item.topic}  [kw: {item.target_keyword}]")


if __name__ == "__main__":
    main()