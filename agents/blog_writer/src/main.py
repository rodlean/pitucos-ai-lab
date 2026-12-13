import argparse
import csv
import time
from pathlib import Path

from agents.blog_writer.src.generator import generate_blog_post, generate_featured_image
from agents.blog_writer.src.wp_client import create_draft_post


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera artigos otimizados para SEO com Gemini e envia como rascunho ao WordPress."
    )
    parser.add_argument("--topic", type=str, help="Tema ou título base do artigo")
    parser.add_argument("--keyword", type=str, help="Palavra-chave principal de foco")
    parser.add_argument("--secondary", type=str, default="", help="Palavras-chave secundárias separadas por vírgula")
    parser.add_argument("--csv", type=str, default="", help="Caminho para arquivo CSV com pautas em lote")
    parser.add_argument("--delay", type=float, default=6.0, help="Intervalo em segundos entre pautas do CSV")
    parser.add_argument("--output-csv", type=str, default="agents/blog_writer/data/batch_results.csv", help="CSV de log do lote")
    parser.add_argument("--dry-run", action="store_true", help="Gera e exibe o rascunho sem enviar ao WP nem gerar imagem")
    return parser.parse_args()


def _split_multi_value(raw: str | None) -> list[str]:
    if not raw:
        return []
    normalized = raw.replace("|", ",").replace(";", ",")
    return [part.strip() for part in normalized.split(",") if part.strip()]


def load_batch_rows(csv_path_str: str) -> list[dict[str, str]]:
    csv_path = Path(csv_path_str)
    if not csv_path.exists():
        raise FileNotFoundError(f"Arquivo CSV não encontrado: {csv_path}")

    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;")
        except csv.Error:
            dialect = csv.excel

        reader = csv.DictReader(f, dialect=dialect)
        if not reader.fieldnames:
            raise ValueError("O arquivo CSV está vazio ou sem cabeçalho.")

        normalized_fields = {name.strip().lower(): name for name in reader.fieldnames if name}
        if "topic" not in normalized_fields or "target_keyword" not in normalized_fields:
            raise ValueError(
                "O CSV precisa conter ao menos as colunas 'topic' e 'target_keyword'. "
                f"Colunas encontradas: {list(normalized_fields.keys())}"
            )

        topic_col = normalized_fields["topic"]
        kw_col = normalized_fields["target_keyword"]
        sec_col = normalized_fields.get("secondary_keywords")

        rows: list[dict[str, str]] = []
        for idx, raw_row in enumerate(reader, start=2):
            topic = (raw_row.get(topic_col) or "").strip()
            keyword = (raw_row.get(kw_col) or "").strip()
            if not topic and not keyword:
                continue
            rows.append(
                {
                    "csv_line": str(idx),
                    "topic": topic,
                    "target_keyword": keyword,
                    "secondary_raw": (raw_row.get(sec_col) or "").strip() if sec_col else "",
                }
            )
        return rows


def write_batch_report(output_path_str: str, records: list[dict[str, str]]) -> None:
    out_path = Path(output_path_str)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["csv_line", "topic", "target_keyword", "status", "seo_title", "wp_post_id", "wp_link", "error"]
    with out_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for rec in records:
            writer.writerow({k: rec.get(k, "") for k in fieldnames})


def process_single_item(topic: str, target_keyword: str, secondary_keywords: list[str], dry_run: bool) -> dict[str, str]:
    if not topic or not target_keyword:
        raise ValueError("O tema ('topic') e a palavra-chave principal ('target_keyword') são obrigatórios.")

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

    if dry_run:
        print("\n[Modo --dry-run] Rascunho não enviado ao WordPress e imagem não gerada.")
        return {"status": "dry-run", "seo_title": draft.seo_title, "wp_post_id": "", "wp_link": "", "error": ""}

    print("\n[2/3] Gerando imagem destacada...")
    featured_image = generate_featured_image(draft.featured_image_prompt)

    print("\n[3/3] Enviando rascunho para o WordPress...")
    created = create_draft_post(draft, status="draft", featured_image=featured_image)
    post_id = str(created.get("id") or "")
    post_link = str(created.get("link") or "")
    print(
        "Sucesso! Rascunho criado no WordPress — "
        f"ID: {post_id} | Link: {post_link} | "
        f"Categorias: {created.get('categories')} | Tags: {created.get('tags')} | "
        f"Imagem: {created.get('featured_media')}"
    )
    return {"status": "ok", "seo_title": draft.seo_title, "wp_post_id": post_id, "wp_link": post_link, "error": ""}


def main() -> None:
    args = parse_args()

    if args.csv:
        rows = load_batch_rows(args.csv)
        if not rows:
            print("Nenhuma pauta válida encontrada no CSV.")
            return

        total = len(rows)
        delay = max(0.0, float(args.delay))
        print(f"Iniciando processamento em lote: {total} pauta(s) | Delay entre itens: {delay}s")

        records: list[dict[str, str]] = []
        ok_count = 0
        err_count = 0

        for idx, row in enumerate(rows, start=1):
            print(f"\n=== Pauta {idx}/{total} (linha CSV {row['csv_line']}) ===")
            secondary_keywords = _split_multi_value(row["secondary_raw"])
            try:
                outcome = process_single_item(
                    topic=row["topic"],
                    target_keyword=row["target_keyword"],
                    secondary_keywords=secondary_keywords,
                    dry_run=args.dry_run,
                )
                ok_count += 1
                records.append({"csv_line": row["csv_line"], "topic": row["topic"], "target_keyword": row["target_keyword"], **outcome})
            except Exception as exc:
                err_count += 1
                print(f"[Erro na linha {row['csv_line']}] {exc}")
                records.append({
                    "csv_line": row["csv_line"],
                    "topic": row["topic"],
                    "target_keyword": row["target_keyword"],
                    "status": "error",
                    "seo_title": "",
                    "wp_post_id": "",
                    "wp_link": "",
                    "error": str(exc),
                })

            if idx < total and delay > 0:
                print(f"\nAguardando {delay:.1f}s antes da próxima pauta...")
                time.sleep(delay)

        write_batch_report(args.output_csv, records)
        print(f"\nResumo do lote: {ok_count} concluída(s), {err_count} com erro. Relatório salvo em: {args.output_csv}")
        return

    topic = (args.topic or input("Tema do artigo: ")).strip()
    target_keyword = (args.keyword or input("Palavra-chave principal: ")).strip()
    secondary_raw = args.secondary or input("Palavras-chave secundárias (separadas por vírgula, opcional): ")
    secondary_keywords = _split_multi_value(secondary_raw)
    process_single_item(topic=topic, target_keyword=target_keyword, secondary_keywords=secondary_keywords, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
