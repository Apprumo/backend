"""Planilha lida do jeito que a pessoa mostrou (mapeamento) ou por um modelo salvo.

Cada pessoa organiza a planilha de um jeito. O mapeamento diz, para um ou mais
blocos de cada aba: em que linha está o cabeçalho, que coluna é a descrição, de
onde vem o valor, a data e o tipo (entrada ou saída) e onde parar de ler.

    {
      "aba_exemplo": "Janeiro",          # aba usada para montar o mapeamento
      "ignorar_abas": ["Rascunho"],
      "ano": 2025,                       # para abas "Janeiro" sem ano
      "blocos": [{
        "linha_cabecalho": 2,            # 1 = primeira linha; 0 = sem cabeçalho
        "coluna_descricao": "A",
        "tipo": "saida",                 # saida, entrada, sinal, coluna,
                                         # colunas_separadas
        "coluna_valor": "B",             # ou coluna_entrada + coluna_saida
        "coluna_tipo": None,
        "data": "aba",                   # coluna, aba (nome do mês) ou fixa
        "coluna_data": None, "mes_fixo": None,
        "coluna_categoria": None, "coluna_forma": None, "coluna_parcela": "C",
        "parar_em": "total",
        "marcar": True,                  # False: vem desmarcado na revisão
        "so_abas_parecidas": True,       # só abas com o mesmo cabeçalho
        "cabecalhos": {"B": "valor"},    # preenchido pelo backend
      }],
    }

A detecção automática (`leitura.ler_automatico`) continua valendo quando não há
mapeamento; `sugerir` a transforma num mapeamento para a pessoa ajustar.
"""

from datetime import date

from apps.importacoes.services.leitura import (
    COLUNAS,
    OPCIONAIS,
    PARCELA,
    ErroLeitura,
    _achar_cabecalho,
    _celula,
    _marcar_repetidas_e_futuras,
    _normal,
    colunas_do_bloco,
    ler_data,
    ler_valor,
    mes_da_aba,
    titulos_da_aba,
)

COLUNAS_DO_BLOCO = (
    "coluna_descricao",
    "coluna_valor",
    "coluna_entrada",
    "coluna_saida",
    "coluna_data",
    "coluna_tipo",
)
LINHAS_NA_PREVIA = 30
COLUNAS_NA_PREVIA = 15
ABAS_NA_PREVIA = 40


def indice(letra):
    """'A' → 0, 'AB' → 27. Vazio → None."""
    if not letra:
        return None
    numero = 0
    for caractere in letra.upper():
        numero = numero * 26 + ord(caractere) - 64
    return numero - 1


def letra(indice_coluna):
    letras = ""
    numero = indice_coluna + 1
    while numero:
        numero, resto = divmod(numero - 1, 26)
        letras = chr(65 + resto) + letras
    return letras


def cabecalhos_do_bloco(linhas, bloco):
    """Texto do cabeçalho em cada coluna usada pelo bloco (para achar abas iguais)."""
    numero = bloco.get("linha_cabecalho") or 0
    if numero < 1 or numero > len(linhas):
        return {}
    linha = linhas[numero - 1]
    return {
        bloco[campo]: _normal(_celula(linha, indice(bloco[campo])))
        for campo in COLUNAS_DO_BLOCO
        if bloco.get(campo)
    }


def _aba_combina(linhas, bloco):
    esperado = bloco.get("cabecalhos") or {}
    if not bloco.get("so_abas_parecidas", True) or not any(esperado.values()):
        return True
    numero = bloco.get("linha_cabecalho") or 0
    if numero < 1 or numero > len(linhas):
        return False
    linha = linhas[numero - 1]
    return all(
        _normal(_celula(linha, indice(coluna))) == texto
        for coluna, texto in esperado.items()
    )


def preparar(mapeamento, abas):
    """Guarda no mapeamento o cabeçalho de cada bloco, lido da aba de exemplo."""
    exemplo = dict(abas).get(mapeamento.get("aba_exemplo") or "")
    if exemplo is not None:
        for bloco in mapeamento["blocos"]:
            bloco["cabecalhos"] = cabecalhos_do_bloco(exemplo, bloco)
    return mapeamento


def _data(linha, bloco, mes_aba):
    if bloco["data"] == "aba":
        return date(mes_aba[0], mes_aba[1], 1) if mes_aba else None
    if bloco["data"] == "fixa":
        ano, mes = (int(p) for p in bloco["mes_fixo"].split("-"))
        return date(ano, mes, 1)
    try:
        return ler_data(_celula(linha, indice(bloco.get("coluna_data"))))
    except ErroLeitura:
        return None


def _numero(linha, coluna):
    try:
        return ler_valor(_celula(linha, indice(coluna)))
    except ErroLeitura:
        return None


def _tipo_e_valor(linha, bloco):
    """(tipo, valor com sinal) ou None quando a linha não tem valor."""
    modo = bloco["tipo"]
    if modo == "colunas_separadas":
        entrada = _numero(linha, bloco.get("coluna_entrada"))
        saida = _numero(linha, bloco.get("coluna_saida"))
        if entrada:
            return "entrada", abs(entrada)
        if saida:
            return "saida", abs(saida)
        return None
    valor = _numero(linha, bloco.get("coluna_valor"))
    if not valor:
        return None
    if modo == "sinal":
        return ("entrada" if valor > 0 else "saida"), valor
    if modo == "coluna":
        # Texto da planilha ("Despesa", "Receita"…); o classificador interpreta.
        return _celula(linha, indice(bloco.get("coluna_tipo"))) or "", valor
    return modo, abs(valor)


def _ler_bloco(nome, linhas, bloco, mes_aba):
    parar = _normal(bloco.get("parar_em") or "")
    lancamentos = []
    for linha in linhas[bloco.get("linha_cabecalho") or 0 :]:
        descricao = _celula(linha, indice(bloco["coluna_descricao"]))
        if parar and _normal(descricao).startswith(parar):
            break
        tipo_valor = _tipo_e_valor(linha, bloco)
        data = _data(linha, bloco, mes_aba)
        if not descricao or tipo_valor is None or data is None:
            continue
        tipo, valor = tipo_valor
        parcela = _celula(linha, indice(bloco.get("coluna_parcela")))
        if PARCELA.match(parcela):
            descricao = f"{descricao} (parcela {parcela})"
        lancamento = {
            "aba": nome,
            "data": data,
            "descricao": descricao[:120],
            "valor": valor,
            "tipo": tipo,
            "marcar": bloco.get("marcar", True),
        }
        for campo in ("categoria", "forma"):
            texto = _celula(linha, indice(bloco.get(f"coluna_{campo}")))
            if texto:
                lancamento[campo] = texto[:80]
        lancamentos.append(lancamento)
    return lancamentos


def ler_com_mapeamento(abas, mapeamento, ano_padrao=None):
    """Aplica o mapeamento em cada aba (menos as ignoradas)."""
    ano = mapeamento.get("ano") or ano_padrao or date.today().year
    ignorar = set(mapeamento.get("ignorar_abas") or ())
    por_mes = all(bloco["data"] == "aba" for bloco in mapeamento["blocos"])
    lancamentos = []
    meses_lidos = set()
    for nome, linhas in abas:
        if nome in ignorar:
            continue
        mes_aba = mes_da_aba(nome, ano)
        da_aba = []
        for bloco in mapeamento["blocos"]:
            if bloco["data"] == "aba" and mes_aba is None:
                continue
            if _aba_combina(linhas, bloco):
                da_aba.extend(_ler_bloco(nome, linhas, bloco, mes_aba))
        if por_mes:
            # Como na leitura automática: aba repetida do mês e meses futuros
            # vêm desmarcados.
            _marcar_repetidas_e_futuras(nome, da_aba, meses_lidos)
        lancamentos.extend(da_aba)
    return lancamentos


# ---- Sugestão: o que a detecção automática entendeu, como mapeamento ----


def _bloco_vazio(**campos):
    bloco = {
        "linha_cabecalho": 1,
        "coluna_descricao": "A",
        "tipo": "saida",
        "coluna_valor": "B",
        "coluna_entrada": None,
        "coluna_saida": None,
        "coluna_tipo": None,
        "data": "aba",
        "coluna_data": None,
        "mes_fixo": None,
        "coluna_categoria": None,
        "coluna_forma": None,
        "coluna_parcela": None,
        "parar_em": "total",
        "marcar": True,
        "so_abas_parecidas": True,
    }
    bloco.update(campos)
    return bloco


def _sugestao_tabela(linhas):
    """Aba com colunas de data, descrição e valor → um bloco."""
    for posicao, linha in enumerate(linhas[:15]):
        _, indices = _achar_cabecalho([linha])
        if indices is None:
            continue
        tem_negativo = any(
            (_numero(outra, letra(indices["valor"])) or 0) < 0
            for outra in linhas[posicao + 1 :]
        )
        tipo = "sinal" if tem_negativo else "saida"
        if indices.get("tipo") is not None:
            tipo = "coluna"
        coluna = {
            campo: letra(indices[campo]) if indices.get(campo) is not None else None
            for campo in (*COLUNAS, *OPCIONAIS)
        }
        return [
            _bloco_vazio(
                linha_cabecalho=posicao + 1,
                coluna_descricao=coluna["descricao"],
                coluna_valor=coluna["valor"],
                coluna_tipo=coluna["tipo"],
                coluna_categoria=coluna["categoria"],
                coluna_forma=coluna["forma"],
                tipo=tipo,
                data="coluna",
                coluna_data=coluna["data"],
                parar_em="",
            )
        ]
    return []


def _sugestao_mensal(linhas):
    """Aba de um mês → um bloco por quadro principal ("Despesa", "Ganhos")."""
    blocos = []
    for i, c, _, (tipo, principal) in titulos_da_aba(linhas):
        if not principal:
            continue
        inicio, col_valor, col_parcela = colunas_do_bloco(linhas, i, c)
        blocos.append(
            _bloco_vazio(
                linha_cabecalho=inicio,
                coluna_descricao=letra(c),
                coluna_valor=letra(col_valor),
                coluna_parcela=letra(col_parcela) if col_parcela is not None else None,
                tipo=tipo,
            )
        )
    return blocos


def _eh_data(texto):
    try:
        ler_data(texto)
    except (ErroLeitura, ValueError):
        return False
    return bool(texto)


def _palpite(linhas):
    """Formato desconhecido: cabeçalho = linha com textos seguida de uma com número.

    Na primeira linha de dados: a coluna com data, a primeira com número (valor)
    e a primeira com texto (descrição). É só um ponto de partida para ajustar.
    """
    for i, linha in enumerate(linhas[:15]):
        textos = [c for c in linha if str(c).strip()]
        dados = next((outra for outra in linhas[i + 1 : i + 4] if any(outra)), None)
        if len(textos) < 2 or dados is None:
            continue
        col_data = col_valor = col_descricao = None
        for c, texto in enumerate(dados):
            texto = str(texto).strip()
            if not texto:
                continue
            if col_data is None and ("/" in texto or "-" in texto) and _eh_data(texto):
                col_data = c
            elif col_valor is None and _numero(dados, letra(c)) is not None:
                col_valor = c
            elif col_descricao is None and _numero(dados, letra(c)) is None:
                col_descricao = c
        if col_valor is not None and col_descricao is not None:
            return [
                _bloco_vazio(
                    linha_cabecalho=i + 1,
                    coluna_descricao=letra(col_descricao),
                    coluna_valor=letra(col_valor),
                    data="coluna" if col_data is not None else "aba",
                    coluna_data=letra(col_data) if col_data is not None else None,
                    parar_em="total",
                )
            ]
    return []


def sugerir(abas, ano_padrao=None):
    """Mapeamento inicial: o da primeira aba que a detecção automática entende."""
    for nome, linhas in abas:
        blocos = _sugestao_tabela(linhas)
        if not blocos and mes_da_aba(nome, ano_padrao or 2000):
            blocos = _sugestao_mensal(linhas)
        if blocos:
            break
    else:
        nome = abas[0][0] if abas else ""
        blocos = (_palpite(abas[0][1]) if abas else []) or [_bloco_vazio()]
    ignorar = [n for n, _ in abas if mes_da_aba(n, 2000) is None and n != nome]
    if blocos[0]["data"] == "coluna":
        ignorar = []
    return preparar(
        {
            "aba_exemplo": nome,
            "ignorar_abas": ignorar,
            "ano": ano_padrao,
            "blocos": blocos,
        },
        abas,
    )


def previa_das_abas(abas):
    """Começo de cada aba, para a pessoa ver as linhas e as colunas."""
    return [
        {
            "nome": nome,
            "mes": (mes_da_aba(nome, None) or (None, None))[1],
            "total_linhas": len(linhas),
            "linhas": [
                [_celula(linha, c)[:40] for c in range(COLUNAS_NA_PREVIA)]
                for linha in linhas[:LINHAS_NA_PREVIA]
            ],
        }
        for nome, linhas in abas[:ABAS_NA_PREVIA]
    ]
