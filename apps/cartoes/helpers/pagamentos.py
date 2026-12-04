from apps.cartoes.models import PagamentoFatura


def faturas_pagas(ids_cartoes):
    """Conjunto de `(cartao_id, mes)` das faturas marcadas como pagas."""
    return set(
        PagamentoFatura.objects.filter(cartao__in=list(ids_cartoes)).values_list(
            "cartao_id",
            "mes_referencia",
        )
    )


def buscar_pagamento_fatura(cartao, mes):
    return PagamentoFatura.objects.filter(cartao=cartao, mes_referencia=mes).first()
