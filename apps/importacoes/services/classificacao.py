"""O que cada linha do extrato vira (§13.3) e os totais da revisão (§13.4).

Tudo vem marcado; só não vem o que já foi lançado ou está fora do período (não
seria criado de novo). A categoria é sugerida pelo que o usuário já lançou.
"""

import re
from datetime import date
from decimal import Decimal

from apps.amigos.helpers.amizades import amizades_aceitas
from apps.amigos.services.divisao import ErroDivisao, calcular_partes
from apps.cartoes.models import Cartao
from apps.cartoes.services.fatura import montar_fatura
from apps.financeiro.enums.forma_pagamento import FormaPagamento
from apps.financeiro.helpers.mes import primeiro_dia
from apps.financeiro.models import Categoria, Despesa, PagamentoDespesa
from apps.financeiro.services.despesas_do_mes import ocorre_no_mes
from apps.financeiro.services.rendas_do_mes import rendas_do_mes
from apps.investimentos.enums.tipos import StatusAtivo
from apps.investimentos.models import Investimento

ZERO = Decimal("0.00")

# O que a linha pode virar.
VIRA_CONTA = (
    "despesa",
    "concilia_despesa",
    "renda",
    "concilia_renda",
    "pagar_fatura",
    "investimento",
    "ignorar",
)
VIRA_FATURA = ("compra", "concilia_parcela", "estorno", "pagamento_fatura", "ignorar")
VIRA_PLANILHA = ("despesa", "despesa_vale", "renda", "renda_vale", "ignorar")
VIRAM_DESPESA = ("despesa", "compra", "despesa_vale")
VIRAM_RENDA = ("renda", "renda_vale", "concilia_renda")

PALAVRAS_ENTRADA = ("receita", "entrada", "renda", "crédito", "credito", "salário")
PALAVRAS_SAIDA = ("despesa", "saída", "saida", "gasto", "débito", "debito", "conta")
PALAVRAS_VALE = {
    "va",
    "vr",
    "vale",
    "alimentação",
    "alimentacao",
    "refeição",
    "refeicao",
    "ticket",
    "alelo",
    "sodexo",
    "pluxee",
    "caju",
    "flash",
}

PALAVRAS_FATURA = ("fatura", "pagto cartao", "pagamento cartao", "pag cartao")
PALAVRAS_INVESTIMENTO = ("aplic", "invest", "cdb", "tesouro", "lci", "lca")
PARCELA = re.compile(r"(\d{1,2})\s*/\s*(\d{1,2})\b")


def _tem(texto, palavras):
    texto = texto.lower()
    return any(p in texto for p in palavras)


def sugerir_categoria(usuario, descricao):
    """Categoria da despesa mais recente com descrição parecida."""
    despesas = Despesa.objects.filter(usuario=usuario).order_by("-data", "-criado_em")
    parecida = despesas.filter(descricao__iexact=descricao).first()
    if parecida is None:
        primeira = descricao.split()[0] if descricao.split() else ""
        if len(primeira) >= 3:
            parecida = despesas.filter(descricao__istartswith=primeira).first()
    return str(parecida.categoria_id) if parecida else None


def _ja_lancada(usuario, data, valor, descricao, cartao=None):
    return Despesa.objects.filter(
        usuario=usuario,
        data=data,
        valor=valor,
        descricao__iexact=descricao,
        cartao=cartao,
    ).exists()


def _conta_a_pagar(usuario, data, valor):
    mes = primeiro_dia(data)
    pagas = set(
        PagamentoDespesa.objects.filter(
            despesa__usuario=usuario, mes_referencia=mes
        ).values_list("despesa_id", flat=True)
    )
    for despesa in Despesa.objects.filter(
        usuario=usuario, forma_pagamento=FormaPagamento.CONTA_A_PAGAR, valor=valor
    ):
        if despesa.pk not in pagas and ocorre_no_mes(despesa, mes):
            return despesa
    return None


def _fatura_paga_com(usuario, data, valor):
    mes = primeiro_dia(data)
    for cartao in Cartao.objects.filter(usuario=usuario):
        if montar_fatura(cartao, mes)["total"] == valor:
            return cartao, mes
    return None


def _ativo_sugerido(usuario, descricao):
    ativos = list(
        Investimento.objects.filter(usuario=usuario, status=StatusAtivo.ATIVO)
    )
    if not ativos:
        return None
    texto = descricao.lower()
    for ativo in ativos:
        if any(p in texto for p in ativo.nome.lower().split() if len(p) >= 3):
            return str(ativo.pk)
    return str(ativos[0].pk)


def _linha(indice, bruta, **campos):
    linha = {
        "indice": indice,
        "data": bruta["data"].isoformat(),
        "descricao": bruta["descricao"],
        "valor": str(abs(bruta["valor"])),
        "vira": "ignorar",
        "situacao": "novo",
        "selecionada": True,
        "categoria": None,
        "referencia": None,
        "mes_referencia": None,
        "investimento": None,
        "compartilhamento": None,
        "categoria_nome": None,
    }
    linha.update(campos)
    return linha


def _da_conta(usuario, indice, bruta):
    valor = abs(bruta["valor"])
    data, descricao = bruta["data"], bruta["descricao"]
    if bruta["valor"] > ZERO:
        mes = primeiro_dia(data)
        for renda in rendas_do_mes(usuario, mes):
            if renda.valor == valor:
                return _linha(
                    indice,
                    bruta,
                    vira="concilia_renda",
                    situacao="concilia",
                    referencia=str(renda.pk),
                )
        return _linha(indice, bruta, vira="renda")
    if _ja_lancada(usuario, data, valor, descricao):
        return _linha(indice, bruta, situacao="ja_lancado", selecionada=False)
    conta = _conta_a_pagar(usuario, data, valor)
    if conta is not None:
        return _linha(
            indice,
            bruta,
            vira="concilia_despesa",
            situacao="concilia",
            referencia=str(conta.pk),
            categoria=str(conta.categoria_id),
        )
    if _tem(descricao, PALAVRAS_FATURA):
        paga = _fatura_paga_com(usuario, data, valor)
        if paga is not None:
            cartao, mes = paga
            return _linha(
                indice,
                bruta,
                vira="pagar_fatura",
                situacao="paga_fatura",
                referencia=str(cartao.pk),
                mes_referencia=mes.isoformat(),
            )
    if _tem(descricao, PALAVRAS_INVESTIMENTO):
        ativo = _ativo_sugerido(usuario, descricao)
        if ativo is not None:
            return _linha(
                indice,
                bruta,
                vira="investimento",
                situacao="carteira",
                investimento=ativo,
            )
    return _linha(
        indice, bruta, vira="despesa", categoria=sugerir_categoria(usuario, descricao)
    )


def _parcela_lancada(usuario, cartao, descricao, valor):
    achado = PARCELA.search(descricao)
    if not achado:
        return None
    numero, total = int(achado.group(1)), int(achado.group(2))
    nome = PARCELA.sub("", descricao).strip()
    for despesa in Despesa.objects.filter(
        usuario=usuario,
        cartao=cartao,
        forma_pagamento=FormaPagamento.PARCELADO,
        numero_parcelas=total,
    ):
        parcela = despesa.parcelas.filter(numero=numero, valor=valor).first()
        if parcela and (not nome or nome.lower()[:5] in despesa.descricao.lower()):
            return despesa
    return None


def _da_fatura(usuario, cartao, indice, bruta):
    valor = abs(bruta["valor"])
    data, descricao = bruta["data"], bruta["descricao"]
    if _tem(descricao, ("estorno", "devolu", "reembolso")):
        return _linha(
            indice,
            bruta,
            vira="estorno",
            situacao="estorno",
            categoria=sugerir_categoria(usuario, descricao),
        )
    if _tem(descricao, ("pagamento", "pgto", "pag fatura")):
        return _linha(indice, bruta, vira="pagamento_fatura", situacao="paga_fatura")
    if _ja_lancada(usuario, data, valor, descricao, cartao):
        return _linha(indice, bruta, situacao="ja_lancado", selecionada=False)
    parcela = _parcela_lancada(usuario, cartao, descricao, valor)
    if parcela is not None:
        return _linha(
            indice,
            bruta,
            vira="concilia_parcela",
            situacao="concilia",
            referencia=str(parcela.pk),
        )
    return _linha(
        indice, bruta, vira="compra", categoria=sugerir_categoria(usuario, descricao)
    )


def _eh_vale(bruta):
    texto = f"{bruta.get('tipo', '')} {bruta.get('forma', '')}".lower()
    return bool(PALAVRAS_VALE & set(re.findall(r"\w+", texto)))


def _eh_entrada(bruta, sem_sinal):
    tipo = bruta.get("tipo", "").lower()
    if _tem(tipo, PALAVRAS_ENTRADA):
        return True
    if _tem(tipo, PALAVRAS_SAIDA):
        return False
    # Planilha só de gastos (tudo positivo e sem coluna de tipo): tudo é saída.
    return not sem_sinal and bruta["valor"] > ZERO


eh_entrada = _eh_entrada


def _da_planilha(usuario, indice, bruta, sem_sinal, categorias):
    valor = abs(bruta["valor"])
    data, descricao = bruta["data"], bruta["descricao"]
    vale = _eh_vale(bruta)
    if _eh_entrada(bruta, sem_sinal):
        repetida = any(
            r.valor == valor and r.descricao.lower() == descricao.lower()
            for r in rendas_do_mes(usuario, primeiro_dia(data))
        )
        if repetida:
            return _linha(indice, bruta, situacao="ja_lancado", selecionada=False)
        return _linha(indice, bruta, vira="renda_vale" if vale else "renda")
    if _ja_lancada(usuario, data, valor, descricao):
        return _linha(indice, bruta, situacao="ja_lancado", selecionada=False)
    nome = bruta.get("categoria")
    categoria = categorias.get(nome.lower()) if nome else None
    if categoria is None and not nome:
        categoria = sugerir_categoria(usuario, descricao)
    return _linha(
        indice,
        bruta,
        vira="despesa_vale" if vale else "despesa",
        categoria=categoria,
        categoria_nome=None if categoria else nome,
    )


def classificar(importacao, brutas):
    linhas = []
    # Sem nenhum valor negativo, linha sem "tipo" é gasto (planilha de despesas).
    sem_sinal = all(b["valor"] >= ZERO for b in brutas)
    categorias = {
        c.nome.lower(): str(c.pk)
        for c in Categoria.objects.filter(usuario=importacao.usuario)
    }
    for indice, bruta in enumerate(sorted(brutas, key=lambda b: b["data"])):
        if not importacao.periodo_inicio <= bruta["data"] <= importacao.periodo_fim:
            linhas.append(_linha(indice, bruta, situacao="fora", selecionada=False))
        elif importacao.tipo == "planilha":
            linha = _da_planilha(
                importacao.usuario, indice, bruta, sem_sinal, categorias
            )
            # A leitura pede desmarcada (bloco de outra pessoa, valor negativo).
            if bruta.get("marcar") is False:
                linha["selecionada"] = False
            linhas.append(linha)
        elif importacao.tipo == "fatura":
            linhas.append(
                _da_fatura(importacao.usuario, importacao.cartao, indice, bruta)
            )
        else:
            linhas.append(_da_conta(importacao.usuario, indice, bruta))
    return linhas


def sua_parte(usuario, linha, forma):
    """Valor da linha que fica para o usuário e o que vai para os amigos."""
    valor = Decimal(linha["valor"])
    divisao = linha.get("compartilhamento")
    if not divisao:
        return valor, ZERO
    amizades = {str(a.pk): a for a in amizades_aceitas(usuario)}
    escolhidas = [amizades[i] for i in divisao["amigos"] if i in amizades]
    partes = {
        amizades[i].pk: Decimal(v)
        for i, v in (divisao.get("partes") or {}).items()
        if i in amizades
    }
    try:
        resultado = calcular_partes(
            valor,
            divisao["divisao"],
            usuario,
            escolhidas,
            partes,
            date.fromisoformat(linha["data"]),
            forma,
        )
    except ErroDivisao:
        return valor, ZERO
    return resultado["sua_parte"], valor - resultado["sua_parte"]


def totais(importacao):
    forma = (
        FormaPagamento.CARTAO if importacao.tipo == "fatura" else FormaPagamento.A_VISTA
    )
    selecionadas = [linha for linha in importacao.linhas if linha["selecionada"]]
    despesas = ZERO
    a_receber = ZERO
    entradas = ZERO
    for linha in selecionadas:
        if linha["vira"] in VIRAM_DESPESA:
            parte, amigos = sua_parte(importacao.usuario, linha, forma)
            despesas += parte
            a_receber += amigos
        elif linha["vira"] == "estorno":
            despesas -= Decimal(linha["valor"])
        elif linha["vira"] in VIRAM_RENDA:
            entradas += Decimal(linha["valor"])
    return {
        "selecionados": len(selecionadas),
        "despesas": despesas,
        "entradas": entradas,
        "a_receber": a_receber,
    }
