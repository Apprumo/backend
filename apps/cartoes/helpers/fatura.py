"""Datas da fatura (§8.2). Só calendário: nada de dinheiro aqui.

O mês da fatura é o mês do **vencimento**. Se o dia de vencimento for maior que o de
fechamento, fatura fecha e vence no mesmo mês; senão, fecha num mês e vence no seguinte.
A fatura reúne as compras do dia seguinte ao fechamento anterior até o fechamento.
"""

from datetime import timedelta

from django.utils import timezone

from apps.financeiro.helpers.mes import dia_no_mes, primeiro_dia, somar_meses


def vence_no_mes_seguinte(cartao):
    return cartao.dia_vencimento <= cartao.dia_fechamento


def datas_da_fatura(cartao, mes):
    """`(fechamento, vencimento)` da fatura do mês `mes`."""
    vencimento = dia_no_mes(cartao.dia_vencimento, mes)
    mes_fechamento = somar_meses(mes, -1) if vence_no_mes_seguinte(cartao) else mes
    fechamento = dia_no_mes(cartao.dia_fechamento, mes_fechamento)
    return fechamento, vencimento


def periodo_da_fatura(cartao, mes):
    """`(primeiro, ultimo)` dia de compra que entra na fatura do mês `mes`."""
    fechamento, _ = datas_da_fatura(cartao, mes)
    anterior, _ = datas_da_fatura(cartao, somar_meses(mes, -1))
    return anterior + timedelta(days=1), fechamento


def mes_da_fatura(cartao, data_compra):
    """Mês da fatura em que cai uma compra feita em `data_compra`."""
    mes_compra = primeiro_dia(data_compra)
    fechamento_no_mes = dia_no_mes(cartao.dia_fechamento, mes_compra)
    mes_fechamento = (
        mes_compra if data_compra <= fechamento_no_mes else somar_meses(mes_compra, 1)
    )
    if vence_no_mes_seguinte(cartao):
        return somar_meses(mes_fechamento, 1)
    return mes_fechamento


def cartao_vale_no_mes(cartao, mes):
    """Cartão excluído: ficam as faturas até o mês da exclusão (§8.1)."""
    if not cartao.excluido or cartao.excluido_em is None:
        return True
    return mes <= primeiro_dia(timezone.localdate(cartao.excluido_em))
