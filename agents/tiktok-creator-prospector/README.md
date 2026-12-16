# TikTok Creator Prospector (`agents/tiktok-creator-prospector`)

[English](#english) | [Português](#português)

---

## English

Creator prospecting and batch-import preparation pipeline built for **Amor de Pitucos** (`amordepitucos.com.br` / **Pitucos Natural**, 100% natural dog treats and chews). It supports raw creator capture via Playwright, heuristic and cooldown filtering, structured qualification with Gemini, batch ranking, and `.xlsx` template generation for manual batch import in TikTok Seller Center.

### Module Structure (`src/`)

- **`scraper.py`**: Captures raw creator profiles from the TikTok Shop page via Playwright using a persistent browser profile (`data/state/browser_profile`).
- **`schemas.py`**: Defines Pydantic v2 data models (`CreatorRawProfile`, `CreatorEvaluation`, `RankedCreatorRecord`, `SeenCreatorEntry`, etc.) for input/output validation.
- **`ingest.py`**: Reads input files (`.json` / `.txt`), normalizes metrics/percentages, and deduplicates profiles before filtering.
- **`filters.py`**: Manages `SeenCreatorsLedger` (history and cooldown window) and runs deterministic heuristic pre-LLM filters.
- **`qualifier.py`**: Runs `CreatorQualifier` with Gemini structured output, request pacing, and automatic retries on `429`/`503`.
- **`ranker.py`**: Orders qualified creators by priority score and slices approved candidates into quota batches (`weekly_quota`).
- **`main.py`**: CLI entry point for Step 2 (ingestion, filtering, Gemini qualification, ranking, and `JSON`/`CSV` export).
- **`hitl/` (`export_batch_template.py`, `models.py`, `reconcile_errors.py`)**: Generates `.xlsx` batch-import files from ranked results, tracks outreach state (`outreach_state.json`), and reconciles upload error sheets.
- **`inviter_dry_run.py`**: Safe dry-run simulation prototype (`DRY_RUN_SAFE`, without send click) for invite drafts.

### Data & State Layout (`data/`)

- **`data/raw/amostra_creators.json`**: Raw creator sample captured in Step 1.
- **`data/processed/ranked_creators_<run_id>.json` and `.csv`**: Full ranked output generated in Step 2.
- **`data/processed/quota_batch_1_<run_id>.csv`**: Priority quota slice generated in Step 2.
- **`data/processed/batch_upload_creators_<qtd>_<timestamp>.xlsx`**: `.xlsx` spreadsheet generated in Step 3 ready for manual batch import in TikTok Seller Center.
- **`data/templates/creator_template.xlsx`**: Official TikTok batch-import template.
- **`data/state/seen_creators.json`**: History of seen/filtered/evaluated creators and cooldown tracking.
- **`data/state/outreach_state.json`**: State store tracking exported batches and idempotency (`export_batch_template.py`).
- **`data/state/browser_profile/`**: Persistent Playwright browser profile.

### Environment & Qualification Rules (Implemented in Code)

- **API Keys (`.env`):** Centralized at the repository root (`C:\Projetos\pitucos-ai-lab\.env`), including `GEMINI_API_KEY`. If `src/main.py` does not call `load_dotenv()` automatically, load `GEMINI_API_KEY` into the PowerShell session before running Step 2.
- **Standalone vs. Internal Modules:** `scraper.py` (Step 1), `main.py` (Step 2), and `hitl/export_batch_template.py` (Step 3) are executed as isolated steps; `schemas.py`, `ingest.py`, `filters.py`, `qualifier.py`, and `ranker.py` support `main.py` internally.
- **Manual Batch Control:** Automated direct invite sending is intentionally excluded from the standard workflow to reduce account block risk; batch uploads remain manual (HITL).

### Operational Commands (3 Isolated Steps)

Run from the agent directory (`C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector`):

```powershell
Set-Location "C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector"
```

#### 1. Collect Raw Creator List (`amostra_creators.json`)
Standalone step to open TikTok Shop with the persistent browser profile and save a fresh raw JSON sample.

```powershell
$env:PYTHONPATH = "."
python -c "from pathlib import Path; from src.scraper import collect_creators_playwright; profs = collect_creators_playwright(Path('data/raw/amostra_creators.json'), Path('data/state/browser_profile'), scroll_steps=8, headless=False, wait_for_enter=True); print('Coletados:', len(profs))"
```

#### 2. Filter, Qualify with Gemini, and Rank (`src.main`)
*(Load `GEMINI_API_KEY` from `..\..\.env` first if `src/main.py` does not load `.env` automatically)*

```powershell
Get-Content "..\..\.env" | Where-Object { $_ -match '^GEMINI_API_KEY=' } | ForEach-Object {
    $k, $v = $_ -split '=', 2
    [Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim().Trim('"').Trim("'"), "Process")
}
$env:PYTHONPATH = "."
python -m src.main --input .\data\raw\amostra_creators.json --quota 50
```

Optional flags for `src.main`:
- `--min-followers 1000` (default: `1000`)
- `--cooldown-days 90` (default: `90`)
- `--model gemini-3.5-flash-lite` (default: `gemini-3.5-flash-lite`)
- `--include-rejected` (includes rejected creators in full exports)
- `--mark-invited` (marks batch 1 as invited in `seen_creators.json`)

#### 3. Generate Batch Import Spreadsheet (`export_batch_template.py`)
Reads the latest `ranked_creators_*.json` in `data/processed/`, respects `data/state/outreach_state.json`, and fills `data/templates/creator_template.xlsx`.

```powershell
$env:PYTHONPATH = "src\hitl"
python .\src\hitl\export_batch_template.py
```

Optional flags for `export_batch_template.py`:
- `--limit 50` (default: `100`, max: `100`)
- `--ranked-json .\data\processed\ranked_creators_<run_id>.json` (uses a specific ranked file)
- `--reexport` (allows re-exporting handles already marked as exported)

### Extras in Development & Resilience

- **`src/hitl/reconcile_errors.py` (In Development):** Post-upload reconciliation of TikTok Seller Center error spreadsheets to update creator statuses in `outreach_state.json`.
- **`src/inviter_dry_run.py` (In Development):** Safe dry-run simulation (`DRY_RUN_SAFE`, no send click) for invite draft filling.
- **`429` / `503` Retries:** Transient rate-limit or high-demand responses during Gemini qualification are retried automatically per creator without aborting the run.

---

## Português

Pipeline de prospecção de criadores e preparação de planilha para *batch import* construído para a **Amor de Pitucos** (`amordepitucos.com.br` / **Pitucos Natural**, petiscos e mordedores 100% naturais para cães). Reúne captura bruta via Playwright, filtragem heurística e *cooldown*, qualificação estruturada com Gemini, ranqueamento em lotes e geração de `.xlsx` para importação manual em lote no TikTok Seller Center.

### Estrutura do Módulo (`src/`)

- **`scraper.py`**: captura perfis brutos da página do TikTok Shop via Playwright usando perfil persistente do navegador (`data/state/browser_profile`).
- **`schemas.py`**: define os modelos de dados Pydantic v2 (`CreatorRawProfile`, `CreatorEvaluation`, `RankedCreatorRecord`, `SeenCreatorEntry`, etc.) para validação de entrada e saída.
- **`ingest.py`**: lê arquivos de entrada (`.json` / `.txt`), normaliza métricas/percentuais e remove duplicatas antes da filtragem.
- **`filters.py`**: gerencia o `SeenCreatorsLedger` (histórico e janela de *cooldown*) e aplica filtros heurísticos determinísticos antes do LLM.
- **`qualifier.py`**: executa o `CreatorQualifier` com saída estruturada do Gemini, espaçamento entre chamadas e *retry* automático em `429`/`503`.
- **`ranker.py`**: ordena os criadores qualificados por pontuação e divide os aprovados em lotes conforme a cota (`weekly_quota`).
- **`main.py`**: ponto de entrada CLI da Etapa 2 (ingestão, filtragem, qualificação no Gemini, ranqueamento e exportação em `JSON` e `CSV`).
- **`hitl/` (`export_batch_template.py`, `models.py`, `reconcile_errors.py`)**: gera planilhas `.xlsx` para *batch import* a partir do ranking, controla o estado de *outreach* (`outreach_state.json`) e reconcilia planilhas de erro pós-upload.
- **`inviter_dry_run.py`**: protótipo de simulação segura (`DRY_RUN_SAFE`, sem clique de envio) para preenchimento de rascunho de convite.

### Organização de Dados e Estado (`data/`)

- **`data/raw/amostra_creators.json`**: amostra bruta de criadores gerada na Etapa 1.
- **`data/processed/ranked_creators_<run_id>.json` e `.csv`**: ranking completo gerado na Etapa 2.
- **`data/processed/quota_batch_1_<run_id>.csv`**: recorte da cota prioritária gerado na Etapa 2.
- **`data/processed/batch_upload_creators_<qtd>_<timestamp>.xlsx`**: planilha `.xlsx` gerada na Etapa 3 pronta para importação manual em lote no TikTok Seller Center.
- **`data/templates/creator_template.xlsx`**: template oficial de importação em lote do TikTok.
- **`data/state/seen_creators.json`**: histórico de criadores vistos/filtrados/avaliados e controle de *cooldown*.
- **`data/state/outreach_state.json`**: controle de estado e idempotência dos lotes exportados (`export_batch_template.py`).
- **`data/state/browser_profile/`**: perfil persistente do navegador usado pelo Playwright.

### Regras de Ambiente e Qualificação (Definidas no Código)

- **Chaves de API (`.env`):** centralizadas na raiz do repositório (`C:\Projetos\pitucos-ai-lab\.env`), incluindo `GEMINI_API_KEY`. Se `src/main.py` ainda não chamar `load_dotenv()` automaticamente, carregue `GEMINI_API_KEY` na sessão do PowerShell antes da Etapa 2.
- **Etapas independentes vs. suporte interno:** `scraper.py` (Etapa 1), `main.py` (Etapa 2) e `hitl/export_batch_template.py` (Etapa 3) são executados em etapas separadas; `schemas.py`, `ingest.py`, `filters.py`, `qualifier.py` e `ranker.py` dão suporte interno ao `main.py`.
- **Controle manual de lote:** o disparo automatizado direto de convites fica fora do fluxo padrão para reduzir risco de bloqueio de conta; o envio em lote permanece manual (HITL).

### Comandos Operacionais (3 Etapas Isoladas)

Execute a partir da pasta do agente (`C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector`):

```powershell
Set-Location "C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector"
```

#### 1. Coletar Lista Bruta de Criadores (`amostra_creators.json`)
Etapa independente para abrir o TikTok Shop com o perfil persistente do navegador e gerar uma nova amostra bruta em JSON.

```powershell
$env:PYTHONPATH = "."
python -c "from pathlib import Path; from src.scraper import collect_creators_playwright; profs = collect_creators_playwright(Path('data/raw/amostra_creators.json'), Path('data/state/browser_profile'), scroll_steps=8, headless=False, wait_for_enter=True); print('Coletados:', len(profs))"
```

#### 2. Filtrar, Qualificar com Gemini e Ranquear (`src.main`)
*(Carregue `GEMINI_API_KEY` de `..\..\.env` antes caso `src/main.py` não carregue o `.env` automaticamente)*

```powershell
Get-Content "..\..\.env" | Where-Object { $_ -match '^GEMINI_API_KEY=' } | ForEach-Object {
    $k, $v = $_ -split '=', 2
    [Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim().Trim('"').Trim("'"), "Process")
}
$env:PYTHONPATH = "."
python -m src.main --input .\data\raw\amostra_creators.json --quota 50
```

Flags opcionais do `src.main`:
- `--min-followers 1000` (padrão: `1000`)
- `--cooldown-days 90` (padrão: `90`)
- `--model gemini-3.5-flash-lite` (padrão: `gemini-3.5-flash-lite`)
- `--include-rejected` (inclui reprovados nas exportações completas)
- `--mark-invited` (marca o lote 1 como convidado no `seen_creators.json`)

#### 3. Gerar Planilha para Batch Import (`export_batch_template.py`)
Lê o `ranked_creators_*.json` mais recente em `data/processed/`, respeita `data/state/outreach_state.json` e preenche `data/templates/creator_template.xlsx`.

```powershell
$env:PYTHONPATH = "src\hitl"
python .\src\hitl\export_batch_template.py
```

Flags opcionais do `export_batch_template.py`:
- `--limit 50` (padrão: `100`, máximo: `100`)
- `--ranked-json .\data\processed\ranked_creators_<run_id>.json` (usa um arquivo ranqueado específico)
- `--reexport` (permite reexportar *handles* já marcados como exportados)

### Extras em Desenvolvimento e Resiliência

- **`src/hitl/reconcile_errors.py` (Em Desenvolvimento):** reconciliação pós-upload de planilhas de erro retornadas pelo TikTok Seller Center para atualizar o status dos criadores em `outreach_state.json`.
- **`src/inviter_dry_run.py` (Em Desenvolvimento):** protótipo de simulação segura (`DRY_RUN_SAFE`, sem clique de envio) para preenchimento de rascunho de convite.
- **Tentativas em `429` / `503`:** oscilações temporárias de limite ou demanda no Gemini passam por nova tentativa automática por criador sem abortar a execução.