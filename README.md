[IO.File]::WriteAllText("$PWD\README.md", @"
# Pitucos AI Lab

[English](#english) | [Português](#português)

---

## English

Practical AI engineering, data validation, and workflow automation lab applied to the **Amor de Pitucos** (`amordepitucos.com.br`) natural pet treats ecosystem—starting with a FastAPI + Pydantic v2 recommendation API and expanding into automated SEO content pipelines.

### Stack & Structure

- **Runtime & API:** Python, FastAPI, Uvicorn
- **Data Validation:** Pydantic v2
- **AI & Content Automation (`agents/blog_writer/`):** Gemini API, Google Search Console topic planning, and WordPress REST API integration
- **Key Root Files:**
  - `main.py` — FastAPI app initialization and route definitions
  - `schemas.py` — Pydantic v2 input and output models
  - `requirements.txt` — Project dependencies
  - `.gitignore` — Excludes virtual environments (`.venv/`), caches (`__pycache__/`), local data exports, and sensitive files

### Running the FastAPI Service Locally

1. Open a terminal in the project root (`pitucos-ai-lab`).
2. Start the local server using the virtual environment's Uvicorn:

   **PowerShell:**
   ````powershell
   .\.venv\Scripts\uvicorn main:app --reload