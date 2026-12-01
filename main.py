from fastapi import FastAPI, HTTPException
from schemas import CaoEntrada, RecomendacaoPetiscoSaida

app = FastAPI(
    title="Amor de Pitucos — API de Recomendação",
    description="API inicial em FastAPI + Pydantic v2 para orientação de petiscos naturais.",
    version="0.1.0",
)


def calcular_recomendacao(cao: CaoEntrada) -> RecomendacaoPetiscoSaida:
    # Regra didática inicial (~10% da energia diária estimada em petiscos naturais)
    limite_gramas = round(cao.peso_kg * 3.5, 1)

    if cao.porte == "pequeno":
        alerta = "Priorize pedaços pequenos e fáceis de mastigar; evite itens duros demais."
        produtos = ["Peito de frango desidratado em tiras finas", "Coração bovino em cubos"]
    elif cao.porte == "medio":
        alerta = "Mantenha controle de porções e supervisão durante mastigação."
        produtos = ["Pulmão bovino desidratado", "Moela desidratada", "Fígado em cubos"]
    else:
        alerta = "Evite petiscos pequenos que possam ser engolidos inteiros sem mastigar."
        produtos = ["Traqueia bovina desidratada", "Esôfago bovino", "Peito de frango inteiro desidratado"]

    return RecomendacaoPetiscoSaida(
        nome_cao=cao.nome_cao,
        peso_kg=cao.peso_kg,
        porte=cao.porte,
        gramas_diarias_max=limite_gramas,
        alerta_seguranca=alerta,
        produtos_sugeridos=produtos,
    )


@app.get("/")
def raiz() -> dict[str, str]:
    return {"status": "online", "projeto": "Amor de Pitucos"}


@app.post("/recomendacoes", response_model=RecomendacaoPetiscoSaida)
def criar_recomendacao(cao: CaoEntrada) -> RecomendacaoPetiscoSaida:
    if cao.peso_kg <= 0:
        raise HTTPException(status_code=400, detail="Peso deve ser maior que zero.")
    return calcular_recomendacao(cao)