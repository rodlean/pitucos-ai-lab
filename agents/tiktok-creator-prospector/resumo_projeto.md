=== RESUMO DO DIRETORIO (C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector) ===

# Mapa: tiktok-creator-prospector
Path: `C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector`

## 1. Estrutura
|-- data/
|   |-- evals/ (...)
|   |-- processed/ (...)
|   |-- raw/ (...)
|   |-- state/ (...)
|   +-- templates/ (...)
|-- evals/
|-- src/
|   |-- hitl/ (...)
|   |-- __init__.py (0 KB)
|   |-- filters.py (5.1 KB)
|   |-- ingest.py (7.6 KB)
|   |-- inviter_dry_run.py (11.4 KB)
|   |-- main.py (8.6 KB)
|   |-- qualifier.py (5.4 KB)
|   |-- ranker.py (2.2 KB)
|   |-- schemas.py (2.7 KB)
|   +-- scraper.py (4.8 KB)
|-- tests/
|-- .gitignore (0.1 KB)
|-- .snapshot_repo.md (6.7 KB)
+-- resumo_projeto.md (39.1 KB)

## 2. Simbolos (.py)

### `src\__init__.py`
- (sem classes ou funcoes)

### `src\filters.py`
- L8: `class SeenCreatorsLedger`
- L11: `def __init__(self, state_path: str | Path = "tiktok-creator-prospector/data/state/seen_creators.json") -> None`
- L16: `def _load(self) -> None`
- L25: `def save(self) -> None`
- L33: `def get(self, handle: str) -> SeenCreatorEntry | None`
- L36: `def was_recently_seen_or_invited(`
- L61: `def record_seen(`
- L97: `def apply_heuristic_filters(`

### `src\hitl\export_batch_template.py`
- L21: `def load_state(state_path: Path) -> OutreachStateStore`
- L27: `def save_state(state: OutreachStateStore, state_path: Path) -> None`
- L32: `def find_latest_ranked_json(processed_dir: Path) -> Path`
- L43: `def parse_ranked_creators(json_path: Path) -> list[RankedCreatorInput]`
- L65: `def export_batch_xlsx(`
- L139: `def main() -> None`

### `src\hitl\models.py`
- L10: `class OutreachStatus(str, Enum)`
- L28: `class RankedCreatorInput(BaseModel)`
- L37: `def normalize_handle(cls, v: Any) -> str`
- L44: `def from_raw_record(cls, raw: dict[str, Any]) -> RankedCreatorInput`
- L67: `class CreatorOutreachRecord(BaseModel)`
- L76: `def touch(self) -> None`
- L80: `class RunTelemetry(BaseModel)`
- L92: `class OutreachStateStore(BaseModel)`

### `src\hitl\reconcile_errors.py`
- L15: `def classify_error_reason(reason: str) -> OutreachStatus`
- L24: `def read_batch_usernames(batch_xlsx: Path) -> list[str]`
- L37: `def read_error_file(error_xlsx: Path) -> dict[str, str]`
- L50: `def reconcile_batch_result(`
- L128: `def main() -> None`

### `src\ingest.py`
- L9: `def parse_count_pt_en(raw_value: str | float | None) -> int | None`
- L50: `def parse_percentage(raw_value: str | float | None) -> float | None`
- L61: `def _extract_from_dict(item: dict[str, Any], source_type: str) -> CreatorRawProfile | None`
- L102: `def _find_creator_dicts(payload: Any) -> list[dict[str, Any]]`
- L118: `def load_creators_from_json(file_path: str | Path) -> list[CreatorRawProfile]`
- L131: `def load_creators_from_text(file_path: str | Path) -> list[CreatorRawProfile]`
- L143: `def flush_block() -> None`
- L208: `def deduplicate_profiles(profiles: list[CreatorRawProfile]) -> list[CreatorRawProfile]`

### `src\inviter_dry_run.py`
- L29: `def find_latest_ranked_json(processed_dir: Path) -> Path`
- L40: `def find_browser_profile_dir(state_dir: Path) -> Path | None`
- L49: `def load_invited_state(state_file: Path) -> dict[str, Any]`
- L61: `def _normalize_entry(row: dict[str, Any]) -> dict[str, Any] | None`
- L97: `def extract_approved_handles(json_path: Path, limit: int | None = None) -> list[dict[str, Any]]`
- L118: `def sanitize_text_for_seller_center(text: str, max_len: int = 500) -> str`
- L123: `def run_dry_run(`
- L255: `def main() -> None`

### `src\main.py`
- L18: `def load_input_profiles(input_path: Path) -> list[CreatorRawProfile]`
- L27: `def export_results(`
- L65: `def write_csv(path: Path, records: list[RankedCreatorRecord]) -> None`
- L104: `def main() -> None`

### `src\qualifier.py`
- L34: `class CreatorQualifier`
- L35: `def __init__(`
- L49: `def _pace_before_call(self) -> None`
- L57: `def _extract_retry_wait_sec(self, err_text: str, attempt: int) -> float`
- L63: `def evaluate(self, profile: CreatorRawProfile) -> CreatorEvaluation`

### `src\ranker.py`
- L6: `def rank_and_batch_creators(`

### `src\schemas.py`
- L8: `class CreatorTier(str, Enum)`
- L15: `class CreatorRawProfile(BaseModel)`
- L31: `def normalize_handle(cls, value: str) -> str`
- L39: `def split_if_string(cls, value: object) -> object`
- L45: `class HeuristicFilterResult(BaseModel)`
- L51: `class CreatorEvaluation(BaseModel)`
- L65: `class RankedCreatorRecord(BaseModel)`
- L73: `class SeenCreatorEntry(BaseModel)`

### `src\scraper.py`
- L12: `def _parse_compact_number(raw: str | None) -> int | None`
- L28: `def _parse_percentage(raw: str | None) -> float | None`
- L37: `def parse_dom_blocks(blocks: list[str]) -> list[CreatorRawProfile]`
- L82: `def collect_creators_playwright(`

=== RECENTES (TOP 15) ===


LastWriteTime       Length FullName                                                                          
-------------       ------ --------                                                                          
16/12/2026 16:51:20  40043 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\resumo_projeto.md     
16/12/2026 13:01:45   5217 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\src\filters.py        
16/12/2026 13:00:37    300 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\.ruff_cache\0.17.7\...
16/12/2026 13:00:37    524 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\.ruff_cache\0.17.7\...
16/12/2026 13:00:37     43 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\.ruff_cache\CACHEDI...
16/12/2026 13:00:37     35 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\.ruff_cache\.gitignore
16/12/2026 12:38:22  11646 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\src\inviter_dry_run.py
16/12/2026 12:38:22   3044 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\src\hitl\models.py    
16/12/2026 12:38:22   5387 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\src\hitl\reconcile_...
16/12/2026 12:38:22   8820 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\src\main.py           
16/12/2026 12:38:22   5490 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\src\qualifier.py      
16/12/2026 12:38:22   5429 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\src\hitl\export_bat...
16/12/2026 12:38:22   7771 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\src\ingest.py         
16/12/2026 10:34:04   6901 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\.snapshot_repo.md     
16/12/2026 10:25:40  12208 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\data\state\outreach...

=== STATUS GIT ===

# Git
## Status
```text
 M ../blog_writer/retry_errors.py
 M ../blog_writer/src/generator.py
 M ../blog_writer/src/plan_topics.py
 M ../blog_writer/src/wp_client.py
 M ../consultor_petiscos/src/schemas.py
 M src/filters.py
 M src/ingest.py
 M src/inviter_dry_run.py
 M src/main.py
 M src/qualifier.py
?? .snapshot_repo.md
?? data/state/outreach_state.json
?? data/templates/
?? resumo_projeto.md
?? src/hitl/
```
## Diff
```diff
diff --git a/agents/blog_writer/retry_errors.py b/agents/blog_writer/retry_errors.py
index dd2252a..40e2cde 100644
--- a/agents/blog_writer/retry_errors.py
+++ b/agents/blog_writer/retry_errors.py
@@ -1,7 +1,9 @@
-´╗┐import csv, sys
+´╗┐import csv
+import sys
 from datetime import datetime, timedelta
 from pathlib import Path
 
+
 def parse_slot(raw: str):
     raw = (raw or "").strip()
     if not raw:
diff --git a/agents/blog_writer/src/generator.py b/agents/blog_writer/src/generator.py
index b03e9ab..c0aeb45 100644
--- a/agents/blog_writer/src/generator.py
+++ b/agents/blog_writer/src/generator.py
@@ -1,12 +1,12 @@
-import requests
 import base64
 import json
 import os
+
+import requests
 from dotenv import load_dotenv
 from google import genai
 from google.genai import types
 
-from agents.blog_writer.src.product_catalog import format_catalog_for_prompt
 from agents.blog_writer.src.schemas import BlogPostDraft
 
 load_dotenv()
@@ -55,7 +55,7 @@ def _get_genai_client() -> genai.Client:
     """Initialize and return an authenticated Google GenAI client."""
     api_key = os.getenv("GEMINI_API_KEY")
     if not api_key:
-        raise EnvironmentError(
+        raise OSError(
             "GEMINI_API_KEY is missing. Set it in your .env file before running the generator."
         )
     return genai.Client(api_key=api_key)
diff --git a/agents/blog_writer/src/plan_topics.py b/agents/blog_writer/src/plan_topics.py
index 2cb0807..58e541c 100644
--- a/agents/blog_writer/src/plan_topics.py
+++ b/agents/blog_writer/src/plan_topics.py
@@ -58,7 +58,7 @@ class TopicBatchPlan(BaseModel):
 def _get_genai_client() -> genai.Client:
     api_key = os.getenv("GEMINI_API_KEY")
     if not api_key:
-        raise EnvironmentError(
+        raise OSError(
             "GEMINI_API_KEY is missing. Set it in your .env file before running plan_topics."
         )
     return genai.Client(api_key=api_key)
diff --git a/agents/blog_writer/src/wp_client.py b/agents/blog_writer/src/wp_client.py
index 61a686c..e7cc4c9 100644
--- a/agents/blog_writer/src/wp_client.py
+++ b/agents/blog_writer/src/wp_client.py
@@ -29,7 +29,7 @@ def _get_wp_config() -> tuple[str, str, str]:
         missing.append("WP_APP_PASSWORD")
 
     if missing:
-        raise EnvironmentError(
+        raise OSError(
             f"Missing WordPress environment variables: {', '.join(missing)}. "
             "Set them in your .env file before publishing."
         )
@@ -222,7 +222,7 @@ def _build_faq_schema_script(faq_items: list) -> str:
         "@type": "FAQPage",
         "mainEntity": main_entity,
     }
-    json_payload = json.dumps(schema_data, ensure_ascii=False, indent=2).replace("</", "<\/")
+    json_payload = json.dumps(schema_data, ensure_ascii=False, indent=2).replace("</", r"<\/")
     return f'\n<script type="application/ld+json">\n{json_payload}\n</script>'
 
 
diff --git a/agents/consultor_petiscos/src/schemas.py b/agents/consultor_petiscos/src/schemas.py
index 8feecc6..405c1d3 100644
--- a/agents/consultor_petiscos/src/schemas.py
+++ b/agents/consultor_petiscos/src/schemas.py
@@ -1,6 +1,6 @@
 from typing import Literal
-from pydantic import BaseModel, Field
 
+from pydantic import BaseModel, Field
 
 SaborPetisco = Literal["banana", "beterraba", "cenoura", "coco", "maracuja"]
 FormatoPetisco = Literal["classico", "treino", "palito"]
diff --git a/agents/tiktok-creator-prospector/src/filters.py b/agents/tiktok-creator-prospector/src/filters.py
index 24d3381..16b33a4 100644
--- a/agents/tiktok-creator-prospector/src/filters.py
+++ b/agents/tiktok-creator-prospector/src/filters.py
@@ -1,5 +1,5 @@
-´╗┐import json
-from datetime import datetime, timedelta, timezone
+import json
+from datetime import UTC, datetime, timedelta
 from pathlib import Path
 
 from src.schemas import CreatorRawProfile, HeuristicFilterResult, SeenCreatorEntry
@@ -43,13 +43,13 @@ class SeenCreatorsLedger:
         if not entry:
             return False, None
 
-        now = reference_time or datetime.now(timezone.utc)
+        now = reference_time or datetime.now(UTC)
         if now.tzinfo is None:
-            now = now.replace(tzinfo=timezone.utc)
+            now = now.replace(tzinfo=UTC)
 
         last_ref = entry.last_invited_at or entry.last_seen_at
         if last_ref.tzinfo is None:
-            last_ref = last_ref.replace(tzinfo=timezone.utc)
+            last_ref = last_ref.replace(tzinfo=UTC)
 
         cutoff = now - timedelta(days=cooldown_days)
         if last_ref >= cutoff:
@@ -67,9 +67,9 @@ class SeenCreatorsLedger:
         seen_at: datetime | None = None,
     ) -> SeenCreatorEntry:
         normalized = handle.strip().lstrip("@").lower()
-        now = seen_at or datetime.now(timezone.utc)
+        now = seen_at or datetime.now(UTC)
         if now.tzinfo is None:
-            now = now.replace(tzinfo=timezone.utc)
+            now = now.replace(tzinfo=UTC)
 
         existing = self.entries.get(normalized)
         if existing:
diff --git a/agents/tiktok-creator-prospector/src/ingest.py b/agents/tiktok-creator-prospector/src/ingest.py
index 63da3ba..9fbc094 100644
--- a/agents/tiktok-creator-prospector/src/ingest.py
+++ b/agents/tiktok-creator-prospector/src/ingest.py
@@ -6,7 +6,7 @@ from typing import Any
 from src.schemas import CreatorRawProfile
 
 
-def parse_count_pt_en(raw_value: str | int | float | None) -> int | None:
+def parse_count_pt_en(raw_value: str | float | None) -> int | None:
     if raw_value is None:
         return None
     if isinstance(raw_value, (int, float)):
@@ -47,7 +47,7 @@ def parse_count_pt_en(raw_value: str | int | float | None) -> int | None:
     return int(round(float(match.group(0)) * multiplier))
 
 
-def parse_percentage(raw_value: str | int | float | None) -> float | None:
+def parse_percentage(raw_value: str | float | None) -> float | None:
     if raw_value is None:
         return None
     if isinstance(raw_value, (int, float)):
diff --git a/agents/tiktok-creator-prospector/src/inviter_dry_run.py b/agents/tiktok-creator-prospector/src/inviter_dry_run.py
index a687a4c..f5a837d 100644
--- a/agents/tiktok-creator-prospector/src/inviter_dry_run.py
+++ b/agents/tiktok-creator-prospector/src/inviter_dry_run.py
@@ -4,7 +4,7 @@ import argparse
 import json
 import os
 import re
-from datetime import datetime, timezone
+from datetime import UTC, datetime
 from pathlib import Path
 from typing import Any
 
@@ -147,7 +147,7 @@ def run_dry_run(
     report: dict[str, Any] = {
         "mode": "DRY_RUN_SAFE (NO_SEND_CLICK)",
         "fill_draft_enabled": fill_draft,
-        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
+        "timestamp_utc": datetime.now(UTC).isoformat(),
         "source_json": str(input_json),
         "target_url": url or DEFAULT_INVITE_URL,
         "invitation_name": prepared_name,
diff --git a/agents/tiktok-creator-prospector/src/main.py b/agents/tiktok-creator-prospector/src/main.py
index e805fd5..de87f9f 100644
--- a/agents/tiktok-creator-prospector/src/main.py
+++ b/agents/tiktok-creator-prospector/src/main.py
@@ -1,11 +1,15 @@
 ´╗┐import argparse
 import csv
 import json
-from datetime import datetime, timezone
+from datetime import UTC, datetime
 from pathlib import Path
 
 from src.filters import SeenCreatorsLedger, apply_heuristic_filters
-from src.ingest import deduplicate_profiles, load_creators_from_json, load_creators_from_text
+from src.ingest import (
+    deduplicate_profiles,
+    load_creators_from_json,
+    load_creators_from_text,
+)
 from src.qualifier import CreatorQualifier
 from src.ranker import rank_and_batch_creators
 from src.schemas import CreatorEvaluation, CreatorRawProfile, RankedCreatorRecord
@@ -198,7 +202,7 @@ def main() -> None:
 
     ledger.save()
 
-    run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
+    run_id = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
     exported = export_results(
         ranked_records=ranked_records,
         batches=batches,
diff --git a/agents/tiktok-creator-prospector/src/qualifier.py b/agents/tiktok-creator-prospector/src/qualifier.py
index bdba2de..26e4115 100644
--- a/agents/tiktok-creator-prospector/src/qualifier.py
+++ b/agents/tiktok-creator-prospector/src/qualifier.py
@@ -1,6 +1,7 @@
 ´╗┐import os
 import re
 import time
+
 from google import genai
 from google.genai import types
 
```

=== ARQUIVOS NUCLEO ===

# Arquivos ($PWD)

## `src\main.py` (225 linhas)
```
   1: import argparse
   2: import csv
   3: import json
   4: from datetime import UTC, datetime
   5: from pathlib import Path
   6: 
   7: from src.filters import SeenCreatorsLedger, apply_heuristic_filters
   8: from src.ingest import (
   9:     deduplicate_profiles,
  10:     load_creators_from_json,
  11:     load_creators_from_text,
  12: )
  13: from src.qualifier import CreatorQualifier
  14: from src.ranker import rank_and_batch_creators
  15: from src.schemas import CreatorEvaluation, CreatorRawProfile, RankedCreatorRecord
  16: 
  17: 
  18: def load_input_profiles(input_path: Path) -> list[CreatorRawProfile]:
  19:     suffix = input_path.suffix.lower()
  20:     if suffix == ".json":
  21:         profiles = load_creators_from_json(input_path)
  22:     else:
  23:         profiles = load_creators_from_text(input_path)
  24:     return deduplicate_profiles(profiles)
  25: 
  26: 
  27: def export_results(
  28:     ranked_records: list[RankedCreatorRecord],
  29:     batches: list[list[RankedCreatorRecord]],
  30:     output_dir: Path,
  31:     run_id: str,
  32: ) -> dict[str, Path]:
  33:     output_dir.mkdir(parents=True, exist_ok=True)
  34: 
  35:     full_json_path = output_dir / f"ranked_creators_{run_id}.json"
  36:     full_csv_path = output_dir / f"ranked_creators_{run_id}.csv"
  37:     quota_csv_path = output_dir / f"quota_batch_1_{run_id}.csv"
  38: 
  39:     full_json_path.write_text(
  40:         json.dumps([r.model_dump(mode="json") for r in ranked_records], indent=2, ensure_ascii=False),
  41:         encoding="utf-8",
  42:     )
  43: 
  44:     fieldnames = [
  45:         "rank_position",
  46:         "batch_index",
  47:         "selected_for_quota",
  48:         "handle",
  49:         "display_name",
  50:         "followers_count",
  51:         "engagement_rate",
  52:         "gmv_raw",
  53:         "categories",
  54:         "approved",
  55:         "tier",
  56:         "focus_pet_type",
  57:         "dog_fit_score",
  58:         "natural_fit_score",
  59:         "content_quality_score",
  60:         "overall_score",
  61:         "justification",
  62:         "outreach_message",
  63:     ]
  64: 
  65:     def write_csv(path: Path, records: list[RankedCreatorRecord]) -> None:
  66:         with path.open("w", newline="", encoding="utf-8-sig") as f:
  67:             writer = csv.DictWriter(f, fieldnames=fieldnames)
  68:             writer.writeheader()
  69:             for r in records:
  70:                 writer.writerow(
  71:                     {
  72:                         "rank_position": r.rank_position,
  73:                         "batch_index": r.batch_index,
  74:                         "selected_for_quota": r.selected_for_quota,
  75:                         "handle": r.profile.handle,
  76:                         "display_name": r.profile.display_name or "",
  77:                         "followers_count": r.profile.followers_count if r.profile.followers_count is not None else "",
  78:                         "engagement_rate": r.profile.engagement_rate if r.profile.engagement_rate is not None else "",
  79:                         "gmv_raw": r.profile.gmv_raw or "",
  80:                         "categories": "; ".join(r.profile.categories),
  81:                         "approved": r.evaluation.approved,
  82:                         "tier": r.evaluation.tier.value,
  83:                         "focus_pet_type": r.evaluation.focus_pet_type,
  84:                         "dog_fit_score": r.evaluation.dog_fit_score,
  85:                         "natural_fit_score": r.evaluation.natural_fit_score,
  86:                         "content_quality_score": r.evaluation.content_quality_score,
  87:                         "overall_score": r.evaluation.overall_score,
  88:                         "justification": r.evaluation.justification,
  89:                         "outreach_message": r.evaluation.outreach_message or "",
  90:                     }
  91:                 )
  92: 
  93:     write_csv(full_csv_path, ranked_records)
  94:     batch_1 = batches[0] if batches else []
  95:     write_csv(quota_csv_path, batch_1)
  96: 
  97:     return {
  98:         "full_json": full_json_path,
  99:         "full_csv": full_csv_path,
 100:         "quota_batch_1_csv": quota_csv_path,
 101:     }
 102: 
 103: 
 104: def main() -> None:
 105:     base_dir = Path(__file__).resolve().parent.parent
 106: 
 107:     parser = argparse.ArgumentParser(description="Pipeline de prospecção de criadores TikTok Shop - Amor de Pitucos")
 108:     parser.add_argument(
 109:         "--input",
 110:         type=Path,
 111:         required=True,
 112:         help="Caminho para o arquivo bruto (.json ou .txt) em data/raw/",
 113:     )
 114:     parser.add_argument(
 115:         "--state",
 116:         type=Path,
 117:         default=base_dir / "data" / "state" / "seen_creators.json",
 118:         help="Caminho do ledger de histórico/idempotência",
 119:     )
 120:     parser.add_argument(
 121:         "--output-dir",
 122:         type=Path,
 123:         default=base_dir / "data" / "processed",
 124:         help="Diretório de saída dos resultados ranqueados",
 125:     )
 126:     parser.add_argument("--quota", type=int, default=50, help="Limite de criadores aprovados no lote principal")
 127:     parser.add_argument("--min-followers", type=int, default=1000, help="Mínimo de seguidores no filtro heurístico")
 128:     parser.add_argument("--max-followers", type=int, default=None, help="Máximo de seguidores no filtro heurístico")
 129:     parser.add_argument("--min-engagement", type=float, default=None, help="Taxa mínima de engajamento (%%%%)")
 130:     parser.add_argument("--cooldown-days", type=int, default=90, help="Janela de bloqueio para repetição (dias)")
 131:     parser.add_argument("--model", type=str, default="gemini-3.5-flash-lite", help="Modelo Gemini para qualificação")
 132:     parser.add_argument(
 133:         "--include-rejected",
 134:         action="store_true",
 135:         help="Inclui também criadores reprovados no ranking final exportado",
 136:     )
 137:     parser.add_argument(
 138:         "--mark-invited",
 139:         action="store_true",
 140:         help="Marca os criadores do lote 1 como convidados no ledger",
 141:     )
 142: 
 143:     args = parser.parse_args()
 144: 
 145:     profiles = load_input_profiles(args.input)
 146:     ledger = SeenCreatorsLedger(state_path=args.state)
 147:     qualifier = CreatorQualifier(model=args.model)
 148: 
 149:     evaluated_pairs: list[tuple[CreatorRawProfile, CreatorEvaluation]] = []
 150:     skipped_count = 0
 151:     error_count = 0
 152: 
 153:     print(f"Perfis únicos carregados: {len(profiles)}")
 154: 
 155:     for profile in profiles:
 156:         heuristic = apply_heuristic_filters(
 157:             profile=profile,
 158:             ledger=ledger,
 159:             min_followers=args.min_followers,
 160:             max_followers=args.max_followers,
 161:             min_engagement_rate=args.min_engagement,
 162:             cooldown_days=args.cooldown_days,
 163:         )
 164:         if not heuristic.passed:
 165:             skipped_count += 1
 166:             reason_str = " | ".join(heuristic.reasons)
 167:             print(f"[FILTRO] @{profile.handle} ignorado: {reason_str}")
 168:             ledger.record_seen(handle=profile.handle, status=f"filtered: {reason_str}")
 169:             continue
 170: 
 171:         try:
 172:             evaluation = qualifier.evaluate(profile)
 173:             evaluated_pairs.append((profile, evaluation))
 174:             ledger.record_seen(
 175:                 handle=profile.handle,
 176:                 status="approved" if evaluation.approved else "rejected",
 177:                 score=evaluation.overall_score,
 178:             )
 179:             print(
 180:                 f"[OK] @{profile.handle} -> approved={evaluation.approved} | "
 181:                 f"tier={evaluation.tier.value} | score={evaluation.overall_score}"
 182:             )
 183:         except Exception as exc:
 184:             error_count += 1
 185:             print(f"[ERRO] @{profile.handle} falhou na qualificação: {exc}")
 186:             ledger.record_seen(handle=profile.handle, status="llm_error")
 187: 
 188:     ranked_records, batches = rank_and_batch_creators(
 189:         evaluated_items=evaluated_pairs,
 190:         weekly_quota=args.quota,
 191:         include_rejected=args.include_rejected,
 192:     )
 193: 
 194:     if args.mark_invited and batches:
 195:         for item in batches[0]:
 196:             ledger.record_seen(
 197:                 handle=item.profile.handle,
 198:                 status="invited_batch_1",
 199:                 score=item.evaluation.overall_score,
 200:                 invited=True,
 201:             )
 202: 
 203:     ledger.save()
 204: 
 205:     run_id = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
 206:     exported = export_results(
 207:         ranked_records=ranked_records,
 208:         batches=batches,
 209:         output_dir=args.output_dir,
 210:         run_id=run_id,
 211:     )
 212: 
 213:     approved_total = sum(1 for r in ranked_records if r.evaluation.approved)
 214:     batch_1_count = len(batches[0]) if batches else 0
 215: 
 216:     print("\n=== Resumo da Execução ===")
 217:     print(f"Avaliados via LLM: {len(evaluated_pairs)} | Filtrados/Ignorados: {skipped_count} | Erros: {error_count}")
 218:     print(f"Aprovados: {approved_total} | Lotes gerados: {len(batches)} | Lote 1 (cota {args.quota}): {batch_1_count}")
 219:     print(f"JSON completo: {exported['full_json']}")
 220:     print(f"CSV completo: {exported['full_csv']}")
 221:     print(f"CSV lote 1 (convites): {exported['quota_batch_1_csv']}")
 222: 
 223: 
 224: if __name__ == "__main__":
 225:     main()
```

## `src\filters.py` (145 linhas)
```
   1: import json
   2: from datetime import UTC, datetime, timedelta
   3: from pathlib import Path
   4: 
   5: from src.schemas import CreatorRawProfile, HeuristicFilterResult, SeenCreatorEntry
   6: 
   7: 
   8: class SeenCreatorsLedger:
   9:     """Controle local de histórico para idempotência e janela de repetição (ex.: 90 dias)."""
  10: 
  11:     def __init__(self, state_path: str | Path = "tiktok-creator-prospector/data/state/seen_creators.json") -> None:
  12:         self.state_path = Path(state_path)
  13:         self.entries: dict[str, SeenCreatorEntry] = {}
  14:         self._load()
  15: 
  16:     def _load(self) -> None:
  17:         if not self.state_path.exists():
  18:             self.entries = {}
  19:             return
  20:         raw = json.loads(self.state_path.read_text(encoding="utf-8"))
  21:         for item in raw:
  22:             entry = SeenCreatorEntry.model_validate(item)
  23:             self.entries[entry.handle.lower()] = entry
  24: 
  25:     def save(self) -> None:
  26:         self.state_path.parent.mkdir(parents=True, exist_ok=True)
  27:         payload = [
  28:             entry.model_dump(mode="json")
  29:             for entry in sorted(self.entries.values(), key=lambda e: e.handle)
  30:         ]
  31:         self.state_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
  32: 
  33:     def get(self, handle: str) -> SeenCreatorEntry | None:
  34:         return self.entries.get(handle.strip().lstrip("@").lower())
  35: 
  36:     def was_recently_seen_or_invited(
  37:         self,
  38:         handle: str,
  39:         cooldown_days: int = 90,
  40:         reference_time: datetime | None = None,
  41:     ) -> tuple[bool, str | None]:
  42:         entry = self.get(handle)
  43:         if not entry:
  44:             return False, None
  45: 
  46:         now = reference_time or datetime.now(UTC)
  47:         if now.tzinfo is None:
  48:             now = now.replace(tzinfo=UTC)
  49: 
  50:         last_ref = entry.last_invited_at or entry.last_seen_at
  51:         if last_ref.tzinfo is None:
  52:             last_ref = last_ref.replace(tzinfo=UTC)
  53: 
  54:         cutoff = now - timedelta(days=cooldown_days)
  55:         if last_ref >= cutoff:
  56:             ref_label = "convidado" if entry.last_invited_at else "avaliado"
  57:             return True, f"Já {ref_label} dentro da janela de {cooldown_days} dias ({last_ref.date().isoformat()})."
  58: 
  59:         return False, None
  60: 
  61:     def record_seen(
  62:         self,
  63:         handle: str,
  64:         status: str = "evaluated",
  65:         score: float | None = None,
  66:         invited: bool = False,
  67:         seen_at: datetime | None = None,
  68:     ) -> SeenCreatorEntry:
  69:         normalized = handle.strip().lstrip("@").lower()
  70:         now = seen_at or datetime.now(UTC)
  71:         if now.tzinfo is None:
  72:             now = now.replace(tzinfo=UTC)
  73: 
  74:         existing = self.entries.get(normalized)
  75:         if existing:
  76:             existing.last_seen_at = now
  77:             existing.last_status = status
  78:             if score is not None:
  79:                 existing.last_score = score
  80:             existing.times_seen += 1
  81:             if invited:
  82:                 existing.last_invited_at = now
  83:             return existing
  84: 
  85:         created = SeenCreatorEntry(
  86:             handle=normalized,
  87:             last_seen_at=now,
  88:             last_invited_at=now if invited else None,
  89:             last_status=status,
  90:             last_score=score,
  91:             times_seen=1,
  92:         )
  93:         self.entries[normalized] = created
  94:         return created
  95: 
  96: 
  97: def apply_heuristic_filters(
  98:     profile: CreatorRawProfile,
  99:     ledger: SeenCreatorsLedger | None = None,
 100:     min_followers: int = 1000,
 101:     max_followers: int | None = None,
 102:     min_engagement_rate: float | None = None,
 103:     cooldown_days: int = 90,
 104: ) -> HeuristicFilterResult:
 105:     """Filtro determinístico rápido antes de gastar tokens com o LLM."""
 106:     reasons: list[str] = []
 107: 
 108:     if ledger is not None:
 109:         blocked, msg = ledger.was_recently_seen_or_invited(profile.handle, cooldown_days=cooldown_days)
 110:         if blocked and msg:
 111:             reasons.append(msg)
 112: 
 113:     if profile.followers_count is not None:
 114:         if profile.followers_count < min_followers:
 115:             reasons.append(f"Seguidores abaixo do mínimo ({profile.followers_count} < {min_followers}).")
 116:         if max_followers is not None and profile.followers_count > max_followers:
 117:             reasons.append(f"Seguidores acima do máximo ({profile.followers_count} > {max_followers}).")
 118: 
 119:     if min_engagement_rate is not None and profile.engagement_rate is not None:
 120:         if profile.engagement_rate < min_engagement_rate:
 121:             reasons.append(
 122:                 f"Taxa de engajamento abaixo do mínimo ({profile.engagement_rate}% < {min_engagement_rate}%)."
 123:             )
 124: 
 125:     combined_text = " ".join(
 126:         [
 127:             " ".join(profile.categories),
 128:             " ".join(profile.badges),
 129:             profile.bio_or_notes or "",
 130:             profile.display_name or "",
 131:         ]
 132:     ).lower()
 133: 
 134:     has_pet_signal = any(
 135:         term in combined_text
 136:         for term in ("pet", "cão", "cães", "cachorro", "dog", "filhote", "veterin", "natural")
 137:     )
 138:     if profile.categories and not has_pet_signal:
 139:         reasons.append(f"Sem sinal de nicho pet/cães nas categorias/contexto ({', '.join(profile.categories)}).")
 140: 
 141:     return HeuristicFilterResult(
 142:         handle=profile.handle,
 143:         passed=len(reasons) == 0,
 144:         reasons=reasons,
 145:     )
```

## `src\qualifier.py` (117 linhas)
```
   1: import os
   2: import re
   3: import time
   4: 
   5: from google import genai
   6: from google.genai import types
   7: 
   8: from src.schemas import CreatorEvaluation, CreatorRawProfile, CreatorTier
   9: 
  10: SYSTEM_INSTRUCTION = """
  11: Você é um analista de parcerias e afiliados especializado no nicho pet brasileiro,
  12: atuando para a marca Amor de Pitucos (Pitucos Natural), que vende petiscos e
  13: mordedores 100% naturais para cães no TikTok Shop.
  14: 
  15: Avalie cada criador com rigor prático:
  16: 1. Priorize criadores com conexão real com CÃES (rotina canina, educação/comportamento,
  17:    saúde/bem-estar, vida com cachorro) e afinidade com alimentação/cuidados NATURAIS.
  18: 2. Penalize ou reprove perfis focados exclusivamente em gatos, perfis fora do nicho pet
  19:    (ex.: casa/construção/achadinhos genéricos sem relação com cães) ou sinais de baixa
  20:    autenticidade quando o contexto indicar isso.
  21: 3. Preencha CreatorEvaluation respeitando os limites de score (0-100) e coerência entre
  22:    approved, tier e overall_score:
  23:    - tier_1: forte fit com cães e produtos naturais, alto potencial de conversão (ex.: overall_score >= 75).
  24:    - tier_2: bom fit, vale convidar após tier_1 (ex.: overall_score entre 55 e 74).
  25:    - tier_3: fit moderado/secundário.
  26:    - rejected: não alinhado ao público de cães ou à proposta natural da marca (approved = false).
  27: 4. Quando approved = true, escreva uma outreach_message curta, natural, direta e
  28:    personalizada ao perfil/contexto do criador, convidando para parceria de afiliados de
  29:    petiscos e mordedores 100% naturais para cães da Amor de Pitucos. Se approved = false,
  30:    deixe outreach_message como null.
  31: """
  32: 
  33: 
  34: class CreatorQualifier:
  35:     def __init__(
  36:         self,
  37:         model: str = "gemini-3.5-flash-lite",
  38:         api_key: str | None = None,
  39:         min_interval_sec: float = 4.5,
  40:         max_retries: int = 4,
  41:     ) -> None:
  42:         resolved_key = api_key or os.getenv("GEMINI_API_KEY")
  43:         self.client = genai.Client(api_key=resolved_key) if resolved_key else genai.Client()
  44:         self.model = model
  45:         self.min_interval_sec = max(0.0, float(min_interval_sec))
  46:         self.max_retries = max(1, int(max_retries))
  47:         self._last_call_ts: float = 0.0
  48: 
  49:     def _pace_before_call(self) -> None:
  50:         if self.min_interval_sec <= 0:
  51:             return
  52:         now = time.monotonic()
  53:         elapsed = now - self._last_call_ts
  54:         if self._last_call_ts > 0 and elapsed < self.min_interval_sec:
  55:             time.sleep(self.min_interval_sec - elapsed)
  56: 
  57:     def _extract_retry_wait_sec(self, err_text: str, attempt: int) -> float:
  58:         match = re.search(r"retry\s+in\s+([0-9]+(?:\.[0-9]+)?)s", err_text, re.IGNORECASE)
  59:         if match:
  60:             return min(90.0, float(match.group(1)) + 2.0)
  61:         return min(60.0, 8.0 * (2 ** attempt))
  62: 
  63:     def evaluate(self, profile: CreatorRawProfile) -> CreatorEvaluation:
  64:         prompt = f"""
  65: Avalie o seguinte criador capturado do TikTok Shop Find Creators:
  66: 
  67: - Handle: @{profile.handle}
  68: - Nome de exibição: {profile.display_name or "não informado"}
  69: - Nível: {profile.level or "não informado"}
  70: - Categorias: {", ".join(profile.categories) if profile.categories else "não informado"}
  71: - Seguidores: {profile.followers_count if profile.followers_count is not None else "não informado"}
  72: - Resumo da audiência: {profile.audience_summary or "não informado"}
  73: - Taxa de engajamento (%): {profile.engagement_rate if profile.engagement_rate is not None else "não informado"}
  74: - GMV / vendas brutas exibidas: {profile.gmv_raw or "não informado"}
  75: - Selos / badges: {", ".join(profile.badges) if profile.badges else "nenhum"}
  76: - Contexto / notas adicionais: {profile.bio_or_notes or "nenhum"}
  77: """
  78:         last_exc: Exception | None = None
  79: 
  80:         for attempt in range(self.max_retries):
  81:             self._pace_before_call()
  82:             self._last_call_ts = time.monotonic()
  83:             try:
  84:                 response = self.client.models.generate_content(
  85:                     model=self.model,
  86:                     contents=prompt,
  87:                     config=types.GenerateContentConfig(
  88:                         system_instruction=SYSTEM_INSTRUCTION,
  89:                         response_mime_type="application/json",
  90:                         response_schema=CreatorEvaluation,
  91:                         temperature=0.2,
  92:                     ),
  93:                 )
  94: 
  95:                 if response.parsed and isinstance(response.parsed, CreatorEvaluation):
  96:                     parsed = response.parsed
  97:                     parsed.handle = profile.handle
  98:                     if not parsed.approved:
  99:                         parsed.tier = CreatorTier.REJECTED
 100:                         parsed.outreach_message = None
 101:                     return parsed
 102: 
 103:                 raise RuntimeError(f"Falha ao obter resposta estruturada válida para @{profile.handle}.")
 104: 
 105:             except Exception as exc:
 106:                 last_exc = exc
 107:                 err_str = str(exc)
 108:                 is_retryable = ("429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "503" in err_str or "UNAVAILABLE" in err_str)
 109:                 if is_retryable and attempt < self.max_retries - 1:
 110:                     wait_sec = self._extract_retry_wait_sec(err_str, attempt)
 111:                     print(f"[RETRY] @{profile.handle} encontrou limite/instabilidade ({err_str[:80]}...). Aguardando {wait_sec:.1f}s...")
 112:                     time.sleep(wait_sec)
 113:                     continue
 114:                 raise
 115: 
 116:         assert last_exc is not None
 117:         raise last_exc
```

## `src\ranker.py` (68 linhas)
```
   1: import math
   2: 
   3: from src.schemas import CreatorEvaluation, CreatorRawProfile, RankedCreatorRecord
   4: 
   5: 
   6: def rank_and_batch_creators(
   7:     evaluated_items: list[tuple[CreatorRawProfile, CreatorEvaluation]],
   8:     weekly_quota: int = 50,
   9:     include_rejected: bool = False,
  10: ) -> tuple[list[RankedCreatorRecord], list[list[RankedCreatorRecord]]]:
  11:     """
  12:     Ordena criadores avaliados por prioridade e fatia os aprovados em lotes
  13:     de tamanho weekly_quota (ex.: até 50 por semana).
  14:     """
  15:     if weekly_quota < 1:
  16:         raise ValueError("weekly_quota deve ser maior ou igual a 1.")
  17: 
  18:     candidates = [
  19:         (profile, evaluation)
  20:         for profile, evaluation in evaluated_items
  21:         if include_rejected or evaluation.approved
  22:     ]
  23: 
  24:     # Critério de ordenação:
  25:     # 1) Aprovados primeiro
  26:     # 2) overall_score maior primeiro
  27:     # 3) natural_fit_score e dog_fit_score como desempate
  28:     # 4) seguidores como desempate final
  29:     sorted_candidates = sorted(
  30:         candidates,
  31:         key=lambda pair: (
  32:             1 if pair[1].approved else 0,
  33:             pair[1].overall_score,
  34:             pair[1].natural_fit_score,
  35:             pair[1].dog_fit_score,
  36:             pair[0].followers_count or 0,
  37:         ),
  38:         reverse=True,
  39:     )
  40: 
  41:     ranked_records: list[RankedCreatorRecord] = []
  42:     batches: list[list[RankedCreatorRecord]] = []
  43: 
  44:     approved_index = 0
  45:     for idx, (profile, evaluation) in enumerate(sorted_candidates, start=1):
  46:         selected = False
  47:         batch_num: int | None = None
  48: 
  49:         if evaluation.approved:
  50:             batch_num = (approved_index // weekly_quota) + 1
  51:             selected = batch_num == 1
  52:             approved_index += 1
  53: 
  54:         record = RankedCreatorRecord(
  55:             profile=profile,
  56:             evaluation=evaluation,
  57:             rank_position=idx,
  58:             selected_for_quota=selected,
  59:             batch_index=batch_num,
  60:         )
  61:         ranked_records.append(record)
  62: 
  63:     approved_only = [r for r in ranked_records if r.evaluation.approved]
  64:     total_batches = math.ceil(len(approved_only) / weekly_quota) if approved_only else 0
  65:     for b in range(1, total_batches + 1):
  66:         batches.append([r for r in approved_only if r.batch_index == b])
  67: 
  68:     return ranked_records, batches
```
