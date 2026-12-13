"""Curated static catalog of store products for contextual, AdSense-safe internal linking."""

PRODUCT_CATALOG: list[dict[str, str]] = [
    {
        "name": "Limpa Patas Pitucos (110ml / 30ml / Kit)",
        "url": "https://amordepitucos.com.br/product/limpa-patas-pitucos/",
        "context": "higiene das patas após passeios, barro ou asfalto; nunca forçar se o tema não falar de patas ou limpeza pós-passeio",
    },
    {
        "name": "FreshWood — Mordedor natural de madeira de café",
        "url": "https://amordepitucos.com.br/product/freshwood-mordedor-natural-de-madeira-de-cafe/",
        "context": "necessidade natural de roer/mastigar de cães, enriquecimento ambiental e desgaste saudável de mordida",
    },
    {
        "name": "ZenWood — Mordedor natural de madeira de café",
        "url": "https://amordepitucos.com.br/product/zenwood-mordedor-natural-de-madeira-de-cafe/",
        "context": "mastigação relaxante e rotina tranquila para cães que gostam de roer",
    },
    {
        "name": "Spray Passeio Natural",
        "url": "https://amordepitucos.com.br/product/spray-passeio-natural/",
        "context": "rotina de passeios ao ar livre e cuidado diário durante saídas com o pet",
    },
    {
        "name": "Roll on Cão Sereno / Cão em Equilíbrio",
        "url": "https://amordepitucos.com.br/product/roll-on-calma-para-caes/",
        "context": "aromaterapia complementar em momentos de agitação, mudanças de rotina ou busca por calma no ambiente",
    },
    {
        "name": "Spray de Ambiente Cão Sereno / Cão em Equilíbrio",
        "url": "https://amordepitucos.com.br/product/spray-de-ambiente-cao-sereno/",
        "context": "ambientação e conforto sensorial do espaço onde o cão descansa ou convive",
    },
    {
        "name": "Balm Hidratante de Patinhas",
        "url": "https://amordepitucos.com.br/product/balm-pomada-creme-hidrante-de-patinhas-cachorro-oleos-essenciais-copaiba-lavanda-manteiga-karite-manga-caes-gatos-pode-lamber/",
        "context": "coxins ressecados, asfalto quente ou piso abrasivo que exigem hidratação das almofadinhas das patas",
    },
    {
        "name": "Balm Hidratante de Focinho",
        "url": "https://amordepitucos.com.br/product/balm-hidratante-de-focinho/",
        "context": "ressecamento do focinho em cães ou gatos",
    },
    {
        "name": "Spray Restaurador Natural",
        "url": "https://amordepitucos.com.br/product/cura-pet-spray-restaurador-natural/",
        "context": "cuidados naturais complementares de pele (sem substituir avaliação veterinária em feridas ou lesões)",
    },
    {
        "name": "Shampoo a Seco (Refrescante / Suave)",
        "url": "https://amordepitucos.com.br/product/shampoo-a-seco-antiqueda-e-fortificante/",
        "context": "higiene rápida do pelo entre banhos tradicionais ou quando o banho com água não é imediato",
    },
    {
        "name": "Produto de Limpeza Hipoalergênico (Multiuso / Eliminador de Odor)",
        "url": "https://amordepitucos.com.br/product/produto-de-limpeza-hipoalergenico-eliminador-de-odor/",
        "context": "limpeza do ambiente da casa, pisos e controle de odores onde o pet circula",
    },
    {
        "name": "Comedouro Elevado Pitucos",
        "url": "https://amordepitucos.com.br/product/comedouro-elevado-pitucos-p/",
        "context": "postura durante a alimentação e conforto ao comer",
    },
    {
        "name": "Gravetos de Catnip (Matatabi)",
        "url": "https://amordepitucos.com.br/product/gravetos-de-catnip-matatabi/",
        "context": "estímulo, brincadeira e enriquecimento ambiental para gatos",
    },
    {
        "name": "Petiscos Naturais e de Treino (Banana c/ Aveia, Cenoura c/ Alecrim, Beterraba c/ Salsa, Coco c/ Iogurte, Maracujá c/ Camomila, Anchovinha Crocante)",
        "url": "https://amordepitucos.com.br/product/box-petiscos-treino-140g-4-unidades-treinamento/",
        "context": "reforço positivo, adestramento, rotina de recompensas ou alimentação natural complementar",
    },
]


def format_catalog_for_prompt() -> str:
    """Format static curated product items as compact reference lines for editorial linking."""
    return "\n".join(
        f"- {item['name']} | URL: {item['url']} | Quando faz sentido: {item['context']}"
        for item in PRODUCT_CATALOG
    )
