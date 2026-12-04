"""Lista fechada do painel inicial e do gráfico da carteira (§14.5, §14.6).

Cada quadro tem tipos e, por tipo, modelos. Tamanho em colunas de uma grade de 6:
2 = 1/3, 3 = 1/2, 4 = 2/3, 6 = linha inteira.
"""

import copy

from apps.autenticacao.helpers.cores import eh_hex

TAMANHOS = (2, 3, 4, 6)

QUADROS = {
    "resumo": {"resumo": ("quadrinhos",)},
    "categorias": {
        "barras": ("horizontais", "nome_na_barra", "colunas"),
        "pizza": ("pizza", "rosca", "meia_lua"),
        "tabela": ("simples", "com_barras"),
    },
    "seis_meses": {
        "barras": ("lado_a_lado", "so_sobra"),
        "linhas": ("retas", "com_area", "com_pontos"),
    },
    "proximas": {"lista": ("cartoes", "linha_do_tempo")},
    "objetivos": {"progresso": ("barras", "aneis")},
    "carteira": {
        "numero": ("so_total", "com_distribuicao"),
        "pizza": ("pizza", "rosca", "meia_lua"),
        "barras": ("horizontais", "nome_na_barra"),
    },
    "faturas": {"lista": ("lista",)},
    "amigos": {"lista": ("lista",)},
}

QUADRINHOS = (
    "rendas",
    "despesas",
    "pagas",
    "a_pagar",
    "guardado",
    "saldo_previsto",
    "amigos",
    "faturas",
    "investido",
)

CARTEIRA_TIPOS = ("pizza", "rosca", "meia_lua", "barras", "tabela")
CARTEIRA_AGRUPAR = ("tipo", "ativo", "instituicao")
CARTEIRA_CORES = ("tema", "vibrante", "suave", "personalizadas")
MAXIMO_CORES_CARTEIRA = 12


def _quadro(id_, visivel, tamanho, tipo, modelo):
    return {
        "id": id_,
        "visivel": visivel,
        "tamanho": tamanho,
        "tipo": tipo,
        "modelo": modelo,
        "mostrar_valores": True,
    }


PADRAO = {
    "quadros": [
        _quadro("resumo", True, 6, "resumo", "quadrinhos"),
        _quadro("categorias", True, 4, "barras", "horizontais"),
        _quadro("proximas", True, 2, "lista", "cartoes"),
        _quadro("objetivos", True, 3, "progresso", "barras"),
        _quadro("carteira", True, 3, "numero", "com_distribuicao"),
        _quadro("seis_meses", False, 6, "barras", "lado_a_lado"),
        _quadro("faturas", False, 3, "lista", "lista"),
        _quadro("amigos", False, 3, "lista", "lista"),
    ],
    "resumo": [
        {
            "id": id_,
            "visivel": id_ in QUADRINHOS[:6],
            "destaque": id_ == "saldo_previsto",
            "largo": False,
        }
        for id_ in QUADRINHOS
    ],
    "grafico_carteira": {
        "tipo": "rosca",
        "agrupar": "tipo",
        "cores": "tema",
        "cores_personalizadas": [],
        "mostrar_valores": True,
        "mostrar_percentuais": True,
    },
}


def padrao():
    return copy.deepcopy(PADRAO)


def _lista_de_objetos(valor, nome):
    if not isinstance(valor, list) or not all(isinstance(i, dict) for i in valor):
        raise ValueError(f"{nome} precisa ser uma lista de objetos.")


def _ids_unicos(itens):
    ids = [item.get("id") for item in itens]
    if len(ids) != len(set(ids)):
        raise ValueError("Há itens repetidos.")


def _booleano(item, campo, padrao_):
    valor = item.get(campo, padrao_)
    if not isinstance(valor, bool):
        raise ValueError(f"'{campo}' precisa ser verdadeiro ou falso.")
    return valor


def validar_quadros(valor):
    _lista_de_objetos(valor, "Quadros")
    _ids_unicos(valor)
    resultado = []
    for item in valor:
        id_ = item.get("id")
        if id_ not in QUADROS:
            raise ValueError(f"Quadro desconhecido: {id_}.")
        tipo, modelo = item.get("tipo"), item.get("modelo")
        if tipo not in QUADROS[id_]:
            raise ValueError(f"O quadro {id_} não tem o tipo {tipo}.")
        if modelo not in QUADROS[id_][tipo]:
            raise ValueError(
                f"O tipo {tipo} do quadro {id_} não tem o modelo {modelo}."
            )
        tamanho = item.get("tamanho")
        if isinstance(tamanho, bool) or tamanho not in TAMANHOS:
            raise ValueError("Tamanho precisa ser 2, 3, 4 ou 6.")
        resultado.append(
            {
                "id": id_,
                "visivel": _booleano(item, "visivel", True),
                "tamanho": tamanho,
                "tipo": tipo,
                "modelo": modelo,
                "mostrar_valores": _booleano(item, "mostrar_valores", True),
            }
        )
    return resultado


def validar_resumo(valor):
    _lista_de_objetos(valor, "Resumo")
    _ids_unicos(valor)
    resultado = []
    for item in valor:
        id_ = item.get("id")
        if id_ not in QUADRINHOS:
            raise ValueError(f"Quadrinho desconhecido: {id_}.")
        resultado.append(
            {
                "id": id_,
                "visivel": _booleano(item, "visivel", True),
                "destaque": _booleano(item, "destaque", False),
                "largo": _booleano(item, "largo", False),
            }
        )
    if sum(1 for item in resultado if item["destaque"]) > 1:
        raise ValueError("Só um quadrinho pode ficar em destaque.")
    return resultado


def validar_grafico_carteira(valor):
    if not isinstance(valor, dict):
        raise ValueError("Gráfico da carteira precisa ser um objeto.")
    escolhas = {
        "tipo": CARTEIRA_TIPOS,
        "agrupar": CARTEIRA_AGRUPAR,
        "cores": CARTEIRA_CORES,
    }
    resultado = {}
    for campo, opcoes in escolhas.items():
        escolhido = valor.get(campo, PADRAO["grafico_carteira"][campo])
        if escolhido not in opcoes:
            raise ValueError(f"Valor inválido para {campo}: {escolhido}.")
        resultado[campo] = escolhido
    cores = valor.get("cores_personalizadas", [])
    if (
        not isinstance(cores, list)
        or len(cores) > MAXIMO_CORES_CARTEIRA
        or not all(eh_hex(cor) for cor in cores)
    ):
        raise ValueError("Cores personalizadas: até 12 cores no formato #RRGGBB.")
    resultado["cores_personalizadas"] = [cor.upper() for cor in cores]
    resultado["mostrar_valores"] = _booleano(valor, "mostrar_valores", True)
    resultado["mostrar_percentuais"] = _booleano(valor, "mostrar_percentuais", True)
    return resultado
