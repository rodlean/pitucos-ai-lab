=== RESUMO DO DIRETORIO (C:\Projetos\pitucos-ai-lab) ===

# Mapa: pitucos-ai-lab
Path: `C:\Projetos\pitucos-ai-lab`

## 1. Estrutura
|-- agents/
|   |-- b2b_prospector/ (...)
|   |-- blog_writer/ (...)
|   |-- consultor_petiscos/ (...)
|   +-- tiktok-creator-prospector/ (...)
|-- .env (0.5 KB)
|-- .env.example (0.3 KB)
|-- .gitignore (0.2 KB)
|-- README.md (1.2 KB)
+-- requirements.txt (0.7 KB)

## 2. Simbolos (.py)

### `agents\blog_writer\retry_errors.py`
- L7: `def parse_slot(raw: str)`
- L18: `def is_failed_row(r: dict) -> bool`
- L23: `def plan_groups(orig_csv: Path, results_csv: Path, interval_h: float, offset_days: int)`
- L84: `def sync_results(results_path: Path, retry_res_path: Path)`

### `agents\blog_writer\src\__init__.py`
- (sem classes ou funcoes)

### `agents\blog_writer\src\generator.py`
- L54: `def _get_genai_client() -> genai.Client`
- L64: `def _trim_to_max_chars(text: str, max_len: int) -> str`
- L72: `def generate_blog_post(`
- L137: `def _image_bytes(data: bytes | str) -> bytes`
- L143: `def generate_featured_image(prompt: str, model_name: str | None = None) -> tuple[bytes, str] | None`

### `agents\blog_writer\src\main.py`
- L11: `def parse_args() -> argparse.Namespace`
- L37: `def _parse_schedule_start(raw: str) -> datetime`
- L49: `def _split_multi_value(raw: str | None) -> list[str]`
- L56: `def load_batch_rows(csv_path_str: str) -> list[dict[str, str]]`
- L101: `def write_batch_report(output_path_str: str, records: list[dict[str, str]]) -> None`
- L122: `def _generate_draft_with_retry(`
- L148: `def process_single_item(`
- L229: `def main() -> None`

### `agents\blog_writer\src\plan_topics.py`
- L36: `class PlannedTopic(BaseModel)`
- L51: `class TopicBatchPlan(BaseModel)`
- L58: `def _get_genai_client() -> genai.Client`
- L67: `def _load_existing_topics_from_csv(path: Path) -> list[str]`
- L96: `def _load_wordpress_existing_items(limit: int = 100) -> list[str]`
- L139: `def _parse_int(val: object) -> int`
- L149: `def _parse_float(val: object, default: float = 0.0) -> float`
- L161: `def _parse_growth_pct(val: object) -> float`
- L175: `def load_ads_opportunities(csv_path_str: str, max_rows: int = 80) -> list[dict[str, str]]`
- L228: `def _load_existing_gsc_page_terms(pages_csv_str: str) -> set[str]`
- L252: `def load_gsc_opportunities(`
- L312: `def _format_opportunities_for_prompt(opportunities: list[dict[str, str]], source_label: str) -> str`
- L328: `def generate_topic_plan(`
- L382: `def save_plan_csv(output_path_str: str, items: list[PlannedTopic], append: bool = False) -> Path`
- L404: `def parse_args() -> argparse.Namespace`
- L421: `def main() -> None`

### `agents\blog_writer\src\product_catalog.py`
- L77: `def format_catalog_for_prompt() -> str`

### `agents\blog_writer\src\schemas.py`
- L4: `class FAQItem(BaseModel)`
- L9: `class BlogPostDraft(BaseModel)`

### `agents\blog_writer\src\wp_client.py`
- L17: `def _get_wp_config() -> tuple[str, str, str]`
- L40: `def _build_full_html(draft: BlogPostDraft) -> str`
- L55: `def _slugify_term(name: str) -> str`
- L62: `def _unique_term_names(names: list[str]) -> list[str]`
- L76: `def _wp_request(`
- L95: `def _find_term_id(`
- L118: `def _create_term(endpoint: str, name: str, auth: tuple[str, str]) -> int`
- L130: `def _resolve_term_ids(`
- L151: `def _upload_featured_image(`
- L192: `def _clean_schema_text(value: str) -> str`
- L199: `def _build_faq_schema_script(faq_items: list) -> str`
- L229: `def create_draft_post(`

### `agents\consultor_petiscos\src\__init__.py`
- (sem classes ou funcoes)

### `agents\consultor_petiscos\src\main.py`
- L70: `def calcular_recomendacao(cao: CaoEntrada) -> RecomendacaoPetiscoSaida`
- L98: `def raiz() -> dict[str, str]`
- L107: `def listar_produtos() -> list[ProdutoCatalogo]`
- L112: `def criar_recomendacao(cao: CaoEntrada) -> RecomendacaoPetiscoSaida`

### `agents\consultor_petiscos\src\schemas.py`
- L10: `class ProdutoCatalogo(BaseModel)`
- L18: `class CaoEntrada(BaseModel)`
- L32: `class RecomendacaoPetiscoSaida(BaseModel)`

### `agents\tiktok-creator-prospector\src\__init__.py`
- (sem classes ou funcoes)

### `agents\tiktok-creator-prospector\src\filters.py`
- L8: `class SeenCreatorsLedger`
- L11: `def __init__(self, state_path: str | Path = "tiktok-creator-prospector/data/state/seen_creators.json") -> None`
- L16: `def _load(self) -> None`
- L25: `def save(self) -> None`
- L33: `def get(self, handle: str) -> SeenCreatorEntry | None`
- L36: `def was_recently_seen_or_invited(`
- L61: `def record_seen(`
- L97: `def apply_heuristic_filters(`

### `agents\tiktok-creator-prospector\src\hitl\export_batch_template.py`
- L21: `def load_state(state_path: Path) -> OutreachStateStore`
- L27: `def save_state(state: OutreachStateStore, state_path: Path) -> None`
- L32: `def find_latest_ranked_json(processed_dir: Path) -> Path`
- L43: `def parse_ranked_creators(json_path: Path) -> list[RankedCreatorInput]`
- L65: `def export_batch_xlsx(`
- L139: `def main() -> None`

### `agents\tiktok-creator-prospector\src\hitl\models.py`
- L10: `class OutreachStatus(str, Enum)`
- L28: `class RankedCreatorInput(BaseModel)`
- L37: `def normalize_handle(cls, v: Any) -> str`
- L44: `def from_raw_record(cls, raw: dict[str, Any]) -> RankedCreatorInput`
- L67: `class CreatorOutreachRecord(BaseModel)`
- L76: `def touch(self) -> None`
- L80: `class RunTelemetry(BaseModel)`
- L92: `class OutreachStateStore(BaseModel)`

### `agents\tiktok-creator-prospector\src\hitl\reconcile_errors.py`
- L15: `def classify_error_reason(reason: str) -> OutreachStatus`
- L24: `def read_batch_usernames(batch_xlsx: Path) -> list[str]`
- L37: `def read_error_file(error_xlsx: Path) -> dict[str, str]`
- L50: `def reconcile_batch_result(`
- L128: `def main() -> None`

### `agents\tiktok-creator-prospector\src\ingest.py`
- L9: `def parse_count_pt_en(raw_value: str | float | None) -> int | None`
- L50: `def parse_percentage(raw_value: str | float | None) -> float | None`
- L61: `def _extract_from_dict(item: dict[str, Any], source_type: str) -> CreatorRawProfile | None`
- L102: `def _find_creator_dicts(payload: Any) -> list[dict[str, Any]]`
- L118: `def load_creators_from_json(file_path: str | Path) -> list[CreatorRawProfile]`
- L131: `def load_creators_from_text(file_path: str | Path) -> list[CreatorRawProfile]`
- L143: `def flush_block() -> None`
- L208: `def deduplicate_profiles(profiles: list[CreatorRawProfile]) -> list[CreatorRawProfile]`

### `agents\tiktok-creator-prospector\src\inviter_dry_run.py`
- L29: `def find_latest_ranked_json(processed_dir: Path) -> Path`
- L40: `def find_browser_profile_dir(state_dir: Path) -> Path | None`
- L49: `def load_invited_state(state_file: Path) -> dict[str, Any]`
- L61: `def _normalize_entry(row: dict[str, Any]) -> dict[str, Any] | None`
- L97: `def extract_approved_handles(json_path: Path, limit: int | None = None) -> list[dict[str, Any]]`
- L118: `def sanitize_text_for_seller_center(text: str, max_len: int = 500) -> str`
- L123: `def run_dry_run(`
- L255: `def main() -> None`

### `agents\tiktok-creator-prospector\src\main.py`
- L18: `def load_input_profiles(input_path: Path) -> list[CreatorRawProfile]`
- L27: `def export_results(`
- L65: `def write_csv(path: Path, records: list[RankedCreatorRecord]) -> None`
- L104: `def main() -> None`

### `agents\tiktok-creator-prospector\src\qualifier.py`
- L34: `class CreatorQualifier`
- L35: `def __init__(`
- L49: `def _pace_before_call(self) -> None`
- L57: `def _extract_retry_wait_sec(self, err_text: str, attempt: int) -> float`
- L63: `def evaluate(self, profile: CreatorRawProfile) -> CreatorEvaluation`

### `agents\tiktok-creator-prospector\src\ranker.py`
- L6: `def rank_and_batch_creators(`

### `agents\tiktok-creator-prospector\src\schemas.py`
- L8: `class CreatorTier(str, Enum)`
- L15: `class CreatorRawProfile(BaseModel)`
- L31: `def normalize_handle(cls, value: str) -> str`
- L39: `def split_if_string(cls, value: object) -> object`
- L45: `class HeuristicFilterResult(BaseModel)`
- L51: `class CreatorEvaluation(BaseModel)`
- L65: `class RankedCreatorRecord(BaseModel)`
- L73: `class SeenCreatorEntry(BaseModel)`

### `agents\tiktok-creator-prospector\src\scraper.py`
- L12: `def _parse_compact_number(raw: str | None) -> int | None`
- L28: `def _parse_percentage(raw: str | None) -> float | None`
- L37: `def parse_dom_blocks(blocks: list[str]) -> list[CreatorRawProfile]`
- L82: `def collect_creators_playwright(`

=== RECENTES (TOP 10) ===


LastWriteTime       Length FullName                                                        
-------------       ------ --------                                                        
16/12/2026 17:24:11  40591 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\r...
16/12/2026 13:01:45   5217 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\s...
16/12/2026 13:00:37    524 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\....
16/12/2026 13:00:37    300 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\....
16/12/2026 13:00:37     35 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\....
16/12/2026 13:00:37     43 C:\Projetos\pitucos-ai-lab\agents\tiktok-creator-prospector\....
16/12/2026 12:38:41    180 C:\Projetos\pitucos-ai-lab\.ruff_cache\0.17.7\607331700086536...
16/12/2026 12:38:41    260 C:\Projetos\pitucos-ai-lab\.ruff_cache\0.17.7\499391678808622...
16/12/2026 12:38:41    436 C:\Projetos\pitucos-ai-lab\.ruff_cache\0.17.7\690639915971291175
16/12/2026 12:38:41    524 C:\Projetos\pitucos-ai-lab\.ruff_cache\0.17.7\113591880663138...

=== STATUS GIT ===

# Git
## Status
```text
 M agents/blog_writer/retry_errors.py
 M agents/blog_writer/src/generator.py
 M agents/blog_writer/src/plan_topics.py
 M agents/blog_writer/src/wp_client.py
 M agents/consultor_petiscos/src/schemas.py
 M agents/tiktok-creator-prospector/src/filters.py
 M agents/tiktok-creator-prospector/src/ingest.py
 M agents/tiktok-creator-prospector/src/inviter_dry_run.py
 M agents/tiktok-creator-prospector/src/main.py
 M agents/tiktok-creator-prospector/src/qualifier.py
?? agents/tiktok-creator-prospector/.snapshot_repo.md
?? agents/tiktok-creator-prospector/data/state/outreach_state.json
?? agents/tiktok-creator-prospector/data/templates/
?? agents/tiktok-creator-prospector/resumo_projeto.md
?? agents/tiktok-creator-prospector/src/hitl/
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
