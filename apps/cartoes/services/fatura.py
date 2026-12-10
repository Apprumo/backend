"""Fatura de um cartão num mês e limite comprometido (§8.2, §8.3).

Total = compras e parcelas da fatura. A sua parte = total − partes de amigos
reconhecidas (amigos chegam na Fase 5; até lá, `de_amigos` = 0).
"""

from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from apps.amigos.services.compartilhamento import partes_reconhecidas
from apps.cartoes.enums.situacao_fatura import SituacaoFatura
from apps.cartoes.helpers.fatura import (
    datas_da_fatura,
    mes_da_fatura,
    periodo_da_fatura,
)
from apps.cartoes.helpers.pagamentos import faturas_pagas
from apps.cartoes.services.lancamentos import lancamentos_do_mes
from apps.financeiro.enums.forma_pagamento import FORMAS_NO_CARTAO, FormaPagamento
from apps.financeiro.enums.repeticao import Repeticao
from apps.financeiro.helpers.mes import formatar_mes, primeiro_dia, somar_meses
from apps.financeiro.models import Despesa
from apps.parcelamentos.models import Parcela

ZERO = Decimal("0.00")


def dinheiro(valor):
    return Decimal(valor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def situacao_da_fatura(cartao, mes, paga, hoje):
    fechamento, vencimento = datas_da_fatura(cartao, mes)
    if paga:
        return SituacaoFatura.PAGA
    if hoje <= fechamento:
        return SituacaoFatura.ABERTA
    if hoje > vencimento:
        return SituacaoFatura.ATRASADA
    return SituacaoFatura.FECHADA_A_PAGAR


def mes_da_fatura_atual(cartao, hoje=None):
    return mes_da_fatura(cartao, hoje or timezone.localdate())


def montar_fatura(cartao, mes, hoje=None):
    hoje = hoje or timezone.localdate()
    itens = lancamentos_do_mes(cartao.usuario_id, mes, hoje, cartao=cartao)
    paga = (cartao.pk, mes) in faturas_pagas({cartao.pk})
    fechamento, vencimento = datas_da_fatura(cartao, mes)
    inicio, _ = periodo_da_fatura(cartao, mes)
    total = sum((item.valor for item in itens), ZERO)
    de_amigos = partes_reconhecidas(itens)
    return {
        "mes": formatar_mes(mes),
        "periodo_inicio": inicio,
        "data_fechamento": fechamento,
        "data_vencimento": vencimento,
        "situacao": situacao_da_fatura(cartao, mes, paga, hoje),
        "total": dinheiro(total),
        "sua_parte": dinheiro(total - de_amigos),
        "de_amigos": dinheiro(de_amigos),
        "lancamentos": [
            {
                "id": item.despesa.pk,
                "descricao": item.despesa.descricao,
                "observacao": item.despesa.observacao,
                "categoria": {
                    "id": item.despesa.categoria_id,
                    "nome": item.despesa.categoria.nome,
                },
                "data": item.despesa.data,
                "valor": dinheiro(item.valor),
                "tipo": _tipo(item.despesa),
                "parcela": (
                    {
                        "numero": item.parcela_numero,
                        "total": item.despesa.numero_parcelas,
                    }
                    if item.parcela_numero
                    else None
                ),
            }
            for item in sorted(
                itens, key=lambda i: (i.despesa.data, i.despesa.criado_em)
            )
        ],
    }


def _tipo(despesa):
    if despesa.forma_pagamento == FormaPagamento.PARCELADO:
        return "parcela"
    if despesa.repeticao == Repeticao.FIXA:
        return "fixa"
    return "compra"


def comprometido_do_cartao(cartao, hoje=None):
    """Compras e parcelas não pagas no cartão, incluindo as parcelas futuras (§8.3).

    A despesa fixa no cartão conta até a fatura atual (as seguintes ainda não existem).
    """
    hoje = hoje or timezone.localdate()
    fatura_atual = mes_da_fatura(cartao, hoje)
    pagas = faturas_pagas({cartao.pk})
    despesas = list(
        Despesa.objects.filter(cartao=cartao, forma_pagamento__in=FORMAS_NO_CARTAO)
    )
    parcelas = {}
    for parcela in Parcela.objects.filter(despesa__in=[d.pk for d in despesas]):
        parcelas.setdefault(parcela.despesa_id, []).append(parcela)
    total = ZERO
    for despesa in despesas:
        inicio = mes_da_fatura(cartao, despesa.data)
        if despesa.forma_pagamento == FormaPagamento.PARCELADO:
            for parcela in parcelas.get(despesa.pk, []):
                mes = somar_meses(inicio, parcela.numero - 1)
                if not parcela.paga and (cartao.pk, mes) not in pagas:
                    total += parcela.valor
        elif despesa.repeticao == Repeticao.FIXA:
            fim = fatura_atual
            if despesa.encerrada_em is not None:
                fim = min(fim, primeiro_dia(despesa.encerrada_em))
            mes = inicio
            while mes <= fim:
                if (cartao.pk, mes) not in pagas:
                    total += despesa.valor
                mes = somar_meses(mes, 1)
        elif (cartao.pk, inicio) not in pagas:
            total += despesa.valor
    return dinheiro(total)


def resumo_do_cartao(cartao, hoje=None):
    """Campos calculados que acompanham o cartão na lista e no detalhe."""
    hoje = hoje or timezone.localdate()
    comprometido = comprometido_do_cartao(cartao, hoje)
    mes = mes_da_fatura_atual(cartao, hoje)
    fatura = montar_fatura(cartao, mes, hoje)
    return {
        "comprometido": comprometido,
        "limite_disponivel": dinheiro(cartao.limite - comprometido),
        "fatura_atual": {
            "mes": fatura["mes"],
            "total": fatura["total"],
            "situacao": fatura["situacao"],
            "data_vencimento": fatura["data_vencimento"],
        },
    }
