from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import duckdb

BASE_URL = "https://huggingface.co/datasets/cnpjaberto/cnpj-dados-receita-brasil-2026-11/resolve/main"
ESTAB_URL = f"{BASE_URL}/estabelecimentos/estabelecimentos0.parquet"
EMPRESAS_URL = f"{BASE_URL}/empresas/empresas0.parquet"
MUNICIPIOS_URL = f"{BASE_URL}/municipios/municipios.parquet"

PORTE_MAP = {
    "00": "NAO_INFORMADO",
    "01": "ME",
    "03": "EPP",
    "05": "DEMAIS",
}

ACCOUNTING_RE = re.compile(
    r"(contab|contador|regulariza|empresarial|assessoria|fiscal|escritorio|legaliza|tribut|auditor|consultoria|adm\.|solucoes)",
    re.IGNORECASE,
)


def is_accounting_email(email: str | None) -> bool:
    if not email:
        return False
    return bool(ACCOUNTING_RE.search(email))


def extract_leads(
    uf: str = "RJ",
    cnae: str = "4789004",
    municipio: str | None = None,
    limit: int = 30,
    output: Path = Path("data/cnpj_rj_enriched.json"),
) -> Path:
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")

    emp_cols = con.sql(f"SELECT * FROM read_parquet('{EMPRESAS_URL}') LIMIT 0").columns
    mun_cols = con.sql(f"SELECT * FROM read_parquet('{MUNICIPIOS_URL}') LIMIT 0").columns

    emp_porte_col = "porte_empresa" if "porte_empresa" in emp_cols else "porte"
    mun_cod_col = mun_cols[0]
    mun_nome_col = mun_cols[1]

    extra_where = ""
    if municipio:
        mun_clean = municipio.strip()
        if mun_clean.isdigit():
            extra_where = f"\n      AND e.municipio = '{mun_clean}'"
        else:
            escaped = mun_clean.upper().replace("'", "''")
            extra_where = f"\n      AND upper(m.{mun_nome_col}) LIKE '%{escaped}%'"

    query = f"""
    SELECT
        e.cnpj_basico || e.cnpj_ordem || e.cnpj_dv AS cnpj,
        e.nome_fantasia,
        emp.razao_social,
        emp.{emp_porte_col} AS porte_codigo,
        e.cnae_fiscal_principal,
        e.cnae_fiscal_secundaria,
        trim(coalesce(e.tipo_logradouro, '') || ' ' || coalesce(e.logradouro, '') ||
             CASE WHEN e.numero IS NOT NULL AND e.numero <> '' THEN ', ' || e.numero ELSE '' END) AS endereco,
        e.bairro,
        e.cep,
        e.uf,
        e.municipio AS municipio_codigo,
        m.{mun_nome_col} AS municipio_nome,
        e.ddd1,
        e.telefone1,
        e.correio_eletronico
    FROM read_parquet('{ESTAB_URL}') e
    LEFT JOIN read_parquet('{EMPRESAS_URL}') emp
      ON e.cnpj_basico = emp.cnpj_basico
    LEFT JOIN read_parquet('{MUNICIPIOS_URL}') m
      ON e.municipio = m.{mun_cod_col}
    WHERE e.cnae_fiscal_principal = '{cnae}'
      AND e.situacao_cadastral = '02'
      AND e.uf = '{uf}'{extra_where}
    LIMIT {limit}
    """

    rows = con.execute(query).fetchall()
    cols = [d[0] for d in con.description]

    places: list[dict[str, object]] = []
    for row in rows:
        rec = dict(zip(cols, row))
        phone = ""
        if rec["ddd1"] and rec["telefone1"]:
            phone = f"+55 {rec['ddd1'].strip()} {rec['telefone1'].strip()}"

        nome_fantasia = (rec["nome_fantasia"] or "").strip()
        razao_social = (rec["razao_social"] or "").strip()
        display_name = nome_fantasia or razao_social or f"Pet Shop CNPJ {rec['cnpj']}"
        email = (rec["correio_eletronico"] or "").strip() or None
        porte_cod = (rec["porte_codigo"] or "").strip()

        places.append({
            "source_id": rec["cnpj"],
            "name": display_name,
            "razao_social": razao_social or None,
            "nome_fantasia": nome_fantasia or None,
            "porte": PORTE_MAP.get(porte_cod, porte_cod or "NAO_INFORMADO"),
            "category": "pet_shop",
            "address": rec["endereco"] or None,
            "neighborhood": (rec["bairro"] or "").strip() or None,
            "city": (rec["municipio_nome"] or "").strip() or f"{uf} ({rec['municipio_codigo']})",
            "uf": rec["uf"],
            "cep": rec["cep"] or None,
            "phone": phone or None,
            "website": None,
            "email": email,
            "possible_accounting_email": is_accounting_email(email),
            "cnae_principal": rec["cnae_fiscal_principal"],
        })

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(places, ensure_ascii=False, indent=2), encoding="utf-8")

    com_tel = sum(1 for p in places if p["phone"])
    com_email = sum(1 for p in places if p["email"])
    contab = sum(1 for p in places if p["possible_accounting_email"])
    print(f"\nSalvo {len(places)} registros em {output}")
    print(f"Com telefone: {com_tel}/{len(places)} | Com e-mail: {com_email}/{len(places)} | Alerta contabilidade: {contab}/{len(places)}")
    for p in places[:8]:
        flag = " [CONTAB?]" if p["possible_accounting_email"] else ""
        print(f"  - {p['name']} ({p['porte']}) | {p['city']} - {p['neighborhood']} | tel={p['phone']} | email={p['email']}{flag}")
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="Extrai leads de CNPJ ativos via DuckDB + Hugging Face Parquet.")
    parser.add_argument("--uf", default="RJ")
    parser.add_argument("--cnae", default="4789004")
    parser.add_argument("--municipio", default=None, help="Codigo SIAFI ou parte do nome do municipio")
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--output", type=Path, default=Path("data/cnpj_rj_enriched.json"))
    args = parser.parse_args()
    extract_leads(uf=args.uf, cnae=args.cnae, municipio=args.municipio, limit=args.limit, output=args.output)


if __name__ == "__main__":
    main()