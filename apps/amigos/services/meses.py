"""Em que meses uma despesa vale e com que valor, sem passar pelo usuário dono.

Usado do lado do amigo (a parte dele entra nos mesmos meses, §7.4) e no "te deve".
"""

from decimal import ROUND_HALF_UP, Decimal

from apps.cartoes.helpers.fatura import datas_da_fatura, mes_da_fatura
from apps.financeiro.enums.forma_pagamento import FORMAS_NO_CARTAO, FormaPagamento
from apps.financeiro.enums.repeticao import Repeticao
from apps.financeiro.helpers.mes import data_no_mes, primeiro_dia, somar_meses
from apps.parcelamentos.models import Parcela

ZERO = Decimal("0.00")
CENTAVO = Decimal("0.01")


def _cabe(despesa, mes, ate):
    if mes > ate:
        return False
    return despesa.encerrada_em is None or mes <= despesa.encerrada_em


def meses_da_despesa(despesa, ate):
    """`[(mes, valor_do_mes, data_no_mes)]` até o mês `ate`, em ordem."""
    no_cartao = despesa.forma_pagamento in FORMAS_NO_CARTAO and despesa.cartao_id
    if despesa.forma_pagamento == FormaPagamento.PARCELADO and no_cartao:
        inicio = mes_da_fatura(despesa.cartao, despesa.data)
        linhas = []
        for parcela in Parcela.objects.filter(despesa=despesa).order_by("numero"):
            mes = somar_meses(inicio, parcela.numero - 1)
            if mes > ate:
                break
            linhas.append((mes, parcela.valor, datas_da_fatura(despesa.cartao, mes)[1]))
        return linhas
    if no_cartao:
        inicio = mes_da_fatura(despesa.cartao, despesa.data)
    else:
        inicio = primeiro_dia(despesa.data)
    if despesa.repeticao != Repeticao.FIXA:
        if inicio > ate:
            return []
        return [(inicio, despesa.valor, _data_do(despesa, no_cartao, inicio))]
    linhas = []
    mes = inicio
    while _cabe(despesa, mes, ate):
        linhas.append((mes, despesa.valor, _data_do(despesa, no_cartao, mes)))
        mes = somar_meses(mes, 1)
    return linhas


def _data_do(despesa, no_cartao, mes):
    if no_cartao:
        return datas_da_fatura(despesa.cartao, mes)[1]
    return data_no_mes(despesa.data, mes)


def parte_no_mes(valor_parte, valor_do_mes, valor_da_despesa):
    """A parte combinada vale sobre o valor da despesa; no mês, na mesma proporção."""
    if valor_do_mes == valor_da_despesa or valor_da_despesa == ZERO:
        return valor_parte
    return (valor_parte * valor_do_mes / valor_da_despesa).quantize(
        CENTAVO, rounding=ROUND_HALF_UP
    )
