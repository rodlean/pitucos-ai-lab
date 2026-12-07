from typing import Literal
from pydantic import BaseModel, Field


SaborPetisco = Literal["banana", "beterraba", "cenoura", "coco", "maracuja"]
FormatoPetisco = Literal["classico", "treino", "palito"]
PorteCao = Literal["pequeno", "medio", "grande"]


class ProdutoCatalogo(BaseModel):
    nome: str
    sabor: SaborPetisco
    formato: FormatoPetisco
    descricao: str
    portes_indicados: list[PorteCao]


class CaoEntrada(BaseModel):
    nome_cao: str = Field(..., min_length=1, max_length=60, description="Nome do cachorro")
    peso_kg: float = Field(
        ...,
        gt=0,
        le=100,
        description="Peso em kg (maior que 0 e até 100 kg)",
    )
    porte: PorteCao = Field(
        ...,
        description="Porte do cão para orientar sugestões",
    )


class RecomendacaoPetiscoSaida(BaseModel):
    nome_cao: str
    peso_kg: float
    porte: str
    gramas_diarias_max: float = Field(..., ge=0, description="Limite diário sugerido em gramas")
    alerta_seguranca: str
    produtos_sugeridos: list[str]