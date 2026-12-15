# Blog Writer Agent (`agents/blog_writer`)

[English](#english) | [Português](#português)

---

## English

Automated SEO content pipeline built for **Amor de Pitucos** (`amordepitucos.com.br`). It transforms search/page CSV exports into deduplicated topic plans, generates structured articles and featured images, and publishes or schedules posts to WordPress via REST API.

### Module Structure (`src/`)

- **`plan_topics.py`**: Parses search query and page CSV exports, cross-checks existing WordPress posts to avoid topic duplication, and saves new topic batches to CSV.
- **`schemas.py`**: Enforces structured JSON output via Pydantic (`BlogPostDraft`, `FAQItem`), including character bounds for `seo_title` (25–85 chars) and `meta_description` (70–165 chars).
- **`generator.py`**: Generates semantic HTML articles, FAQs, SEO metadata, and featured image prompts, applying word-boundary sanitization (`_trim_to_max_chars`) before final schema validation.
- **`wp_client.py`**: Resolves or creates WordPress categories and tags, uploads featured images, and creates posts as `draft` or `future` (scheduled).
- **`main.py`**: CLI entry point for single-topic or CSV batch execution with `--dry-run`, `--schedule-start`, and `--schedule-interval`.

### Data Layout (`data/`)

- **Input CSV exports (`queries.csv`, `pages.csv`, etc.):** Local search/page exports placed in `data/` for topic planning (ignored by Git).
- **`pautas_*.csv`**: Generated topic plans ready for batch execution (ignored by Git, except `pautas_exemplo.csv` if tracked).
- **`batch_results*.csv`**: Per-run execution logs showing succeeded/failed rows and scheduled timestamps (ignored by Git).

### Prompt & SEO Rules (Implemented in Code)

System and prompt instructions live in `plan_topics.py` and `generator.py`:
- **Audience & Language:** Natural Brazilian Portuguese written for pet owners, mobile-friendly short paragraphs, and Google AdSense-compliant informational depth.
- **SEO Metadata:** Targets ~50–60 chars for `seo_title` (hard cap at 85 chars with clean word-boundary trimming) and up to 165 chars for `meta_description`.
- **Internal Linking:** Contextual and restrained (1–2 relevant internal links when genuinely helpful).

### Operational Commands (Run from Project Root)

#### 1. Plan Topics from CSV Exports
*(Replace the input/output CSV filenames in `data/` as needed)*
```powershell
.\.venv\Scripts\python.exe -m agents.blog_writer.src.plan_topics --gsc-csv "agents\blog_writer\data\Consultas.csv" --pages-csv "agents\blog_writer\data\Páginas.csv" --audience "cães e gatos" --count 10 --output "agents\blog_writer\data\pautas_proximo.csv"
```

#### 2. Dry-Run Simulation (No Image Upload or WordPress Write)
```powershell
.\.venv\Scripts\python.exe -m agents.blog_writer.src.main --csv "agents\blog_writer\data\pautas_proximo.csv" --dry-run --schedule-start "2026-12-27 09:00" --schedule-interval 24
```

#### 3. Batch Schedule Posts in WordPress (`future`)
```powershell
.\.venv\Scripts\python.exe -m agents.blog_writer.src.main --csv "agents\blog_writer\data\pautas_proximo.csv" --output-csv "agents\blog_writer\data\batch_results.csv" --delay 8 --schedule-start "2026-12-27 09:00" --schedule-interval 24
```

#### 4. Create a Single Post (Draft or Scheduled)
- **As a draft (omit `--schedule-start`):**
```powershell
.\.venv\Scripts\python.exe -m agents.blog_writer.src.main --topic "Cachorro pode comer pitaya? Tipos e cuidados" --keyword "cachorro pode comer pitaya" --secondary "pode dar pitaya para cachorro,pitaya cachorro pode comer,frutas permitidas para cães"
```
- **Scheduled for a specific date/time:**
```powershell
.\.venv\Scripts\python.exe -m agents.blog_writer.src.main --topic "Cachorro pode comer pitaya? Tipos e cuidados" --keyword "cachorro pode comer pitaya" --secondary "pode dar pitaya para cachorro,pitaya cachorro pode comer,frutas permitidas para cães" --schedule-start "2026-12-27 09:00"
```
### Batch Retry Failed Items (`retry_errors.ps1`)

Automatically retries failed rows from `batch_results.csv`, grouping contiguous topics to preserve the scheduling cadence, shifting past dates forward by `+PastOffsetDays` (default: `10` days), and removing items that succeed from `batch_results.csv`:

```powershell
.\agents\blog_writer\retry_errors.ps1
With optional parameters:
PowerShell
.\agents\blog_writer\retry_errors.ps1 -PastOffsetDays 10 -IntervalHours 24 -Delay 8

### Resilience & Troubleshooting

- **`503 UNAVAILABLE` (High Model Demand):** Transient server-side capacity spikes on Gemini models are retried automatically per item; isolated row failures do not abort the entire batch and are logged in `batch_results.csv` for selective re-runs.

---

## Português

Pipeline automatizado de conteúdo SEO construído para o **Amor de Pitucos** (`amordepitucos.com.br`). Transforma exportações CSV de consultas e páginas em pautas sem repetição, gera artigos estruturados e imagens destacadas e publica ou agenda posts no WordPress via REST API.

### Estrutura do Módulo (`src/`)

- **`plan_topics.py`**: lê exportações CSV de consultas e páginas, cruza com os posts já existentes no WordPress para evitar repetição e salva novos lotes de pautas em CSV.
- **`schemas.py`**: valida a saída estruturada em JSON via Pydantic (`BlogPostDraft`, `FAQItem`), garantindo limites como `seo_title` (25–85 caracteres) e `meta_description` (70–165 caracteres).
- **`generator.py`**: gera artigos em HTML semântico, FAQs, metadados SEO e prompts de imagem destacada, aplicando corte limpo por palavra (`_trim_to_max_chars`) antes da validação final.
- **`wp_client.py`**: resolve ou cria categorias e tags no WordPress, envia a imagem destacada e cria posts como `draft` (rascunho) ou `future` (agendado).
- **`main.py`**: ponto de entrada CLI para execução avulsa ou em lote via CSV com `--dry-run`, `--schedule-start` e `--schedule-interval`.

### Organização de Dados (`data/`)

- **Exportações CSV de entrada:** arquivos locais colocados em `data/` para planejamento de pautas (ignorados pelo Git).
- **`pautas_*.csv`**: lotes de pautas gerados para processamento (ignorados pelo Git, exceto `pautas_exemplo.csv` se versionado).
- **`batch_results*.csv`**: relatórios locais de execução mostrando linhas concluídas/com erro e datas agendadas (ignorados pelo Git).

### Regras de Prompt e SEO (Definidas no Código)

As instruções de sistema e prompt ficam centralizadas em `plan_topics.py` e `generator.py`:
- **Público e idioma:** português brasileiro natural voltado a tutores de cães e gatos, parágrafos curtos para leitura mobile e profundidade informativa alinhada ao Google AdSense.
- **Metadados SEO:** busca natural de ~50–60 caracteres para `seo_title` (teto técnico de 85 caracteres com corte por palavra) e até 165 caracteres para `meta_description`.
- **Links internos:** inserção contextual e moderada (1–2 links internos relevantes quando fizerem sentido real).

### Comandos Operacionais (Rodar na Raiz do Projeto)

#### 1. Planejar Pautas a partir de Exportações CSV
*(Basta substituir os nomes dos arquivos CSV de entrada/saída em `data/` conforme necessário)*
```powershell
.\.venv\Scripts\python.exe -m agents.blog_writer.src.plan_topics --gsc-csv "agents\blog_writer\data\Consultas.csv" --pages-csv "agents\blog_writer\data\Páginas.csv" --audience "cães e gatos" --count 10 --output "agents\blog_writer\data\pautas_proximo.csv"
```

#### 2. Simulação `--dry-run` (Sem Gerar Imagem nem Escrever no WordPress)
```powershell
.\.venv\Scripts\python.exe -m agents.blog_writer.src.main --csv "agents\blog_writer\data\pautas_proximo.csv" --dry-run --schedule-start "2026-12-27 09:00" --schedule-interval 24
```

#### 3. Agendar Lote de Posts no WordPress (`future`)
```powershell
.\.venv\Scripts\python.exe -m agents.blog_writer.src.main --csv "agents\blog_writer\data\pautas_proximo.csv" --output-csv "agents\blog_writer\data\batch_results.csv" --delay 8 --schedule-start "2026-12-27 09:00" --schedule-interval 24
```

#### 4. Criar Post Avulso (Rascunho ou Agendado)
- **Como rascunho (sem `--schedule-start`):**
```powershell
.\.venv\Scripts\python.exe -m agents.blog_writer.src.main --topic "Cachorro pode comer pitaya? Tipos e cuidados" --keyword "cachorro pode comer pitaya" --secondary "pode dar pitaya para cachorro,pitaya cachorro pode comer,frutas permitidas para cães"
```
- **Agendado para data/hora específica:**
```powershell
.\.venv\Scripts\python.exe -m agents.blog_writer.src.main --topic "Cachorro pode comer pitaya? Tipos e cuidados" --keyword "cachorro pode comer pitaya" --secondary "pode dar pitaya para cachorro,pitaya cachorro pode comer,frutas permitidas para cães" --schedule-start "2026-12-27 09:00"
```
### Reprocessar falhas em lote (`retry_errors.ps1`)

Reprocessa automaticamente as linhas com erro do `batch_results.csv`, agrupando pautas contíguas para preservar a cadência de agendamento, empurrando datas passadas em `+PastOffsetDays` (padrão: `10` dias) e removendo do `batch_results.csv` os itens que passarem a ter sucesso:

```powershell
.\agents\blog_writer\retry_errors.ps1
Com parâmetros opcionais:
.\agents\blog_writer\retry_errors.ps1 -PastOffsetDays 10 -IntervalHours 24 -Delay 8

### Resiliência e Solução de Problemas

- **`503 UNAVAILABLE` (Alta Demanda do Modelo):** oscilações temporárias nos servidores do Gemini passam por tentativas automáticas por item; falhas pontuais não interrompem o lote inteiro e ficam registradas em `batch_results.csv` para reprocessamento seletivo.