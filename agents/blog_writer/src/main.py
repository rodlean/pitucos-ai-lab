import argparse
import csv
import time
from datetime import datetime, timedelta
from pathlib import Path

from agents.blog_writer.src.generator import generate_blog_post, generate_featured_image
from agents.blog_writer.src.wp_client import create_draft_post


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera artigos otimizados para SEO com Gemini e envia como rascunho ou agendado ao WordPress."
    )
    parser.add_argument("--topic", type=str, help="Tema ou título base do artigo")
    parser.add_argument("--keyword", type=str, help="Palavra-chave principal de foco")
    parser.add_argument("--secondary", type=str, default="", help="Palavras-chave secundárias separadas por vírgula")
    parser.add_argument("--csv", type=str, default="", help="Caminho para arquivo CSV com pautas em lote")
    parser.add_argument("--delay", type=float, default=6.0, help="Intervalo em segundos entre pautas do CSV")
    parser.add_argument("--output-csv", type=str, default="agents/blog_writer/data/batch_results.csv", help="CSV de log do lote")
    parser.add_argument("--dry-run", action="store_true", help="Gera e exibe o rascunho sem enviar ao WP nem gerar imagem")
    parser.add_argument(
        "--schedule-start",
        type=str,
        default="",
        help="Data/hora inicial para agendamento (ex.: '2026-12-17 09:00'). Se omitido, salva como rascunho.",
    )
    parser.add_argument(
        "--schedule-interval",
        type=float,
        default=24.0,
        help="Intervalo em horas entre cada post agendado (padrão: 24.0 = 1 por dia).",
    )
    return parser.parse_args()


def _parse_schedule_start(raw: str) -> datetime:
    cleaned = raw.strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M"):
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    raise ValueError(
        f"Formato inválido para --schedule-start: '{raw}'. Use 'AAAA-MM-DD HH:MM' (ex.: '2026-12-17 09:00')."
    )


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
    fieldnames = [
        "csv_line",
        "topic",
        "target_keyword",
        "status",
        "scheduled_for",
        "seo_title",
        "wp_post_id",
        "wp_link",
        "error",
    ]
    with out_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for rec in records:
            writer.writerow({k: rec.get(k, "") for k in fieldnames})


def _generate_draft_with_retry(
    topic: str,
    target_keyword: str,
    secondary_keywords: list[str],
    max_retries: int = 3,
):
    last_exc: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            return generate_blog_post(
                topic=topic,
                target_keyword=target_keyword,
                secondary_keywords=secondary_keywords,
            )
        except Exception as exc:
            last_exc = exc
            msg = str(exc)
            is_transient = "503" in msg or "UNAVAILABLE" in msg or "429" in msg or "RESOURCE_EXHAUSTED" in msg
            if not is_transient or attempt == max_retries:
                raise
            wait_sec = 5.0 * attempt
            print(f"[Aviso] Instabilidade temporária do modelo ({attempt}/{max_retries}). Tentando novamente em {wait_sec:.0f}s...")
            time.sleep(wait_sec)
    raise last_exc  # pragma: no cover


def process_single_item(
    topic: str,
    target_keyword: str,
    secondary_keywords: list[str],
    dry_run: bool,
    publish_date: str | None = None,
) -> dict[str, str]:
    if not topic or not target_keyword:
        raise ValueError("O tema ('topic') e a palavra-chave principal ('target_keyword') são obrigatórios.")

    print(f"\n[1/3] Gerando artigo com Gemini sobre: '{topic}'...")
    draft = _generate_draft_with_retry(
        topic=topic,
        target_keyword=target_keyword,
        secondary_keywords=secondary_keywords,
    )

    print(f"Título SEO: {draft.seo_title}")
    print(f"Slug: {draft.slug}")
    print(f"Meta Description: {draft.meta_description}")
    print(f"FAQs geradas: {len(draft.faq)}")
    print(f"Categorias sugeridas: {', '.join(draft.suggested_categories)}")
    print(f"Tags sugeridas: {', '.join(draft.suggested_tags)}")
    print(f"Alt da imagem: {draft.featured_image_alt}")
    print(f"Prompt da imagem: {draft.featured_image_prompt}")

    if dry_run:
        mode_msg = f"agendamento para {publish_date}" if publish_date else "rascunho"
        print(f"\n[Dry-Run] Finalizado antes de gerar imagem e enviar ({mode_msg}) ao WordPress.")
        return {
            "status": "dry_run",
            "scheduled_for": publish_date or "",
            "seo_title": draft.seo_title,
            "wp_post_id": "",
            "wp_link": "",
            "error": "",
        }

    print("\n[2/3] Gerando imagem destacada...")
    featured_image = None
    try:
        featured_image = generate_featured_image(draft.featured_image_prompt)
    except Exception as exc:
        print(f"[Aviso] Falha ao gerar imagem destacada: {exc}")

    has_featured_image = bool(featured_image)
    effective_publish_date = publish_date if has_featured_image else None
    target_status = "future" if effective_publish_date else "draft"

    if publish_date and not has_featured_image:
        print("[Aviso] Imagem destacada indisponível; salvando como rascunho (draft) em vez de agendar.")

    action_label = (
        f"Agendando post para {effective_publish_date}"
        if target_status == "future"
        else "Enviando rascunho"
    )
    print(f"\n[3/3] {action_label} no WordPress...")
    created = create_draft_post(
        draft,
        status=target_status,
        featured_image=featured_image,
        publish_date=effective_publish_date,
    )
    post_id = str(created.get("id", ""))
    post_link = str(created.get("link", ""))
    post_status = str(created.get("status", target_status))
    sched_info = f" | Agendado para: {effective_publish_date}" if effective_publish_date else ""
    print(
        f"Sucesso! Post ({post_status}) no WordPress — ID: {post_id}{sched_info} | Link: {post_link}"
    )
    return {
        "status": post_status,
        "scheduled_for": effective_publish_date or "",
        "seo_title": draft.seo_title,
        "wp_post_id": post_id,
        "wp_link": post_link,
        "error": "",
    }


def main() -> None:
    args = parse_args()
    start_dt = _parse_schedule_start(args.schedule_start) if args.schedule_start.strip() else None

    if args.csv:
        rows = load_batch_rows(args.csv)
        if not rows:
            print("Nenhuma pauta válida encontrada no CSV.")
            return

        total = len(rows)
        delay = max(0.0, float(args.delay))
        sched_msg = (
            f" | Agendamento a partir de {start_dt.strftime('%Y-%m-%d %H:%M')} (a cada {args.schedule_interval}h)"
            if start_dt
            else " | Modo: rascunho"
        )
        print(f"Iniciando processamento em lote: {total} pauta(s) | Delay: {delay}s{sched_msg}")

        records: list[dict[str, str]] = []
        ok_count = 0
        err_count = 0

        for idx, row in enumerate(rows, start=1):
            print(f"\n=== Pauta {idx}/{total} (linha CSV {row['csv_line']}) ===")
            secondary_keywords = _split_multi_value(row["secondary_raw"])
            publish_date = (
                (start_dt + timedelta(hours=args.schedule_interval * (idx - 1))).strftime("%Y-%m-%dT%H:%M:%S")
                if start_dt
                else None
            )
            try:
                outcome = process_single_item(
                    topic=row["topic"],
                    target_keyword=row["target_keyword"],
                    secondary_keywords=secondary_keywords,
                    dry_run=args.dry_run,
                    publish_date=publish_date,
                )
                ok_count += 1
                records.append(
                    {
                        "csv_line": row["csv_line"],
                        "topic": row["topic"],
                        "target_keyword": row["target_keyword"],
                        **outcome,
                    }
                )
            except Exception as exc:
                err_count += 1
                print(f"[Erro na linha {row['csv_line']}] {exc}")
                records.append(
                    {
                        "csv_line": row["csv_line"],
                        "topic": row["topic"],
                        "target_keyword": row["target_keyword"],
                        "status": "error",
                        "scheduled_for": publish_date or "",
                        "seo_title": "",
                        "wp_post_id": "",
                        "wp_link": "",
                        "error": str(exc),
                    }
                )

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
    publish_date = start_dt.strftime("%Y-%m-%dT%H:%M:%S") if start_dt else None
    process_single_item(
        topic=topic,
        target_keyword=target_keyword,
        secondary_keywords=secondary_keywords,
        dry_run=args.dry_run,
        publish_date=publish_date,
    )


if __name__ == "__main__":
    main()