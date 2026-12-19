# ai-b2b-prospector

Pipeline em Python para descobrir, enriquecer, qualificar e priorizar estabelecimentos locais (pet shops, clinicas veterinarias e espacos pet) em uma fila de revisao humana (HITL) para a prospeccao B2B da Pitucos Natural.

## Fluxo Atual
1. Descoberta: provedores intercambiaveis (LocalFileProvider, OverpassProvider) e extracao CNPJ via DuckDB + Parquet (CNAE 4789004).
2. Enriquecimento: coleta publica com limite de concorrencia, retry com backoff + jitter e cache SQLite com TTL.
3. Qualificacao deterministica: pontuacao por regras em Python, deteccao de possivel e-mail de contabilidade, cruzamento com base de referencia, catalogo/canal sugeridos e rascunho de abordagem.
4. Fila HITL: deduplicacao, status de revisao e exportacao em JSON e CSV.
5. Orquestracao: CLI e funcao run_pipeline.

## Comandos Rapidos
- Testes: `python -m pytest -q`
- Lint/Format: `ruff check .` e `ruff format --check .`
- Extracao CNPJ por municipio: `python .\scripts\extract_cnpj_leads.py --uf RJ --cnae 4789004 --municipio "RIO DE JANEIRO" --limit 150 --output .\data\cnpj_rio_capital_150.json`

## Proxima Etapa Planejada
- Camada opcional de IA e integracao externa (LLM/RAG e automacoes) com validacao Pydantic e fallback deterministico.
