from fastapi import FastAPI, HTTPException
from schemas import CaoEntrada, ProdutoCatalogo, RecomendacaoPetiscoSaida

app = FastAPI(
    title="Amor de Pitucos — API de Recomendação",
    description="API em FastAPI + Pydantic v2 com o catálogo de petiscos naturais Amor de Pitucos.",
    version="0.2.1",
)

CATALOGO_AMOR_DE_PITUCOS: list[ProdutoCatalogo] = [
    ProdutoCatalogo(
        nome="Petisco Natural de Banana — Formato Clássico",
        sabor="banana",
        formato="classico",
        descricao="Petisco natural sabor banana no formato clássico para o dia a dia.",
        portes_indicados=["pequeno", "medio"],
    ),
    ProdutoCatalogo(
        nome="Petisco Natural de Banana — Formato Treino",
        sabor="banana",
        formato="treino",
        descricao="Petisco natural sabor banana no formato treino, prático para recompensas frequentes.",
        portes_indicados=["pequeno", "medio", "grande"],
    ),
    ProdutoCatalogo(
        nome="Petisco Natural de Beterraba — Formato Clássico",
        sabor="beterraba",
        formato="classico",
        descricao="Petisco natural sabor beterraba no formato clássico.",
        portes_indicados=["pequeno", "medio"],
    ),
    ProdutoCatalogo(
        nome="Petisco Natural de Beterraba — Formato Treino",
        sabor="beterraba",
        formato="treino",
        descricao="Petisco natural sabor beterraba no formato treino para sessões de adestramento.",
        portes_indicados=["pequeno", "medio", "grande"],
    ),
    ProdutoCatalogo(
        nome="Petisco Natural de Cenoura — Formato Clássico",
        sabor="cenoura",
        formato="classico",
        descricao="Petisco natural sabor cenoura no formato clássico.",
        portes_indicados=["pequeno", "medio"],
    ),
    ProdutoCatalogo(
        nome="Petisco Natural de Cenoura — Formato Treino",
        sabor="cenoura",
        formato="treino",
        descricao="Petisco natural sabor cenoura no formato treino.",
        portes_indicados=["pequeno", "medio", "grande"],
    ),
    ProdutoCatalogo(
        nome="Palito Natural de Coco",
        sabor="coco",
        formato="palito",
        descricao="Palito natural sabor coco para mastigação e entretenimento.",
        portes_indicados=["medio", "grande"],
    ),
    ProdutoCatalogo(
        nome="Palito Natural de Maracujá",
        sabor="maracuja",
        formato="palito",
        descricao="Palito natural sabor maracujá para momentos de calma e mastigação.",
        portes_indicados=["pequeno", "medio", "grande"],
    ),
]


def calcular_recomendacao(cao: CaoEntrada) -> RecomendacaoPetiscoSaida:
    # Regra inicial (~10% da energia diária estimada em petiscos naturais)
    limite_gramas = round(cao.peso_kg * 3.5, 1)

    if cao.porte == "pequeno":
        alerta = "Priorize o formato Treino ou fraccione em pedaços menores para facilitar a mastigação."
    elif cao.porte == "medio":
        alerta = "Mantenha controle de porções diárias e deixe água fresca sempre disponível."
    else:
        alerta = "Combine formatos Treino e Palito conforme a atividade e evite que o cão engula inteiro."

    produtos = [
        item.nome
        for item in CATALOGO_AMOR_DE_PITUCOS
        if cao.porte in item.portes_indicados
    ]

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
    return {
        "status": "online",
        "projeto": "Amor de Pitucos",
        "catalogo": "https://amordepitucos.com.br/",
    }


@app.get("/produtos", response_model=list[ProdutoCatalogo])
def listar_produtos() -> list[ProdutoCatalogo]:
    return CATALOGO_AMOR_DE_PITUCOS


@app.post("/recomendacoes", response_model=RecomendacaoPetiscoSaida)
def criar_recomendacao(cao: CaoEntrada) -> RecomendacaoPetiscoSaida:
    if cao.peso_kg <= 0:
        raise HTTPException(status_code=400, detail="Peso deve ser maior que zero.")
    return calcular_recomendacao(cao)