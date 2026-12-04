from apps.financeiro.enums.repeticao import Repeticao
from apps.financeiro.helpers.mes import mes_atual, primeiro_dia
from apps.financeiro.models import Despesa, PagamentoDespesa


def buscar_despesa(usuario, pk):
    """Despesa do usuário ou `None` (de outro usuário também é `None` → 404)."""
    return (
        Despesa.objects.filter(usuario=usuario, pk=pk)
        .select_related("categoria")
        .first()
    )


def mes_padrao(despesa, mes):
    """Mês pedido no body; sem ele, o da data (variável) ou o atual (fixa)."""
    if mes is not None:
        return mes
    if despesa.repeticao == Repeticao.VARIAVEL:
        return primeiro_dia(despesa.data)
    return mes_atual()


def campos_alterados(despesa, dados, campos):
    """Algum dos `campos` vem no PATCH com valor diferente do atual?"""
    return any(
        campo in dados and dados[campo] != getattr(despesa, campo) for campo in campos
    )


def buscar_pagamento(despesa, mes):
    return PagamentoDespesa.objects.filter(despesa=despesa, mes_referencia=mes).first()
