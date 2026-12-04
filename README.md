# Pitucos AI Lab

Laboratório prático de engenharia de IA, validação de dados e automação aplicado ao ecossistema **Amor de Pitucos**, começando com uma API de recomendação de petiscos naturais em **FastAPI** e **Pydantic v2**.

## Stack e Estrutura
- **Runtime / API:** Python, FastAPI, Uvicorn
- **Validação de dados:** Pydantic (v2)
- **Arquivos principais:**
  - `main.py` — definição das rotas e inicialização da aplicação FastAPI
  - `schemas.py` — modelos de entrada e saída validados com Pydantic v2
  - `requirements.txt` — dependências do projeto
  - `.gitignore` — exclusão de ambientes virtuais (`.venv/`), cache (`__pycache__/`) e arquivos sensíveis


## Como rodar a API localmente

1. Abra o terminal na pasta raiz do projeto (`pitucos-ai-lab`).
2. Inicie o servidor local usando o Uvicorn do ambiente virtual:

   **No PowerShell:**
   ```powershell
   .\.venv\Scripts\uvicorn main:app --reload