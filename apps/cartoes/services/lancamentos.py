"""Despesas no cartão e parcelas que caem na fatura de um mês (§5.2, §8.2).

A situação vem da fatura: paga se a fatura do mês está paga (ou, na parcela, se ela
foi paga sozinha); senão atrasada depois do vencimento; senão a pagar.
"""

from apps.cartoes.helpers.fatura import (
    cartao_vale_no_mes,
    datas_da_fatura,
    mes_da_fatura,
)
from apps.cartoes.helpers.pagamentos import faturas_pagas
from apps.financeiro.enums.forma_pagamento import (
    FORMAS_NO_CARTAO,
    MAXIMO_PARCELAS,
    FormaPagamento,
)
from apps.financeiro.enums.repeticao import Repeticao
from apps.financeiro.enums.situacao_despesa import SituacaoDespesa
from apps.financeiro.helpers.mes import meses_entre, somar_meses, ultimo_dia
from apps.financeiro.helpers.ocorrencia import OcorrenciaDespesa
from apps.financeiro.models import Despesa
from apps.parcelamentos.models import Parcela


def situacao_no_cartao(paga, vencimento, hoje):
    if paga:
        return SituacaoDespesa.PAGA
    if vencimento < hoje:
        return SituacaoDespesa.ATRASADA
    return SituacaoDespesa.A_PAGAR


def _parcelas_por_despesa(ids):
    resultado = {}
    for parcela in Parcela.objects.filter(despesa__in=ids):
        resultado.setdefault(parcela.despesa_id, {})[parcela.numero] = parcela
    return resultado


def lancamentos_do_mes(usuario, mes, hoje, cartao=None):
    """Ocorrências do mês `mes` das despesas no cartão do usuário (ou de um cartão)."""
    inicio_janela = somar_meses(mes, -(MAXIMO_PARCELAS + 2))
    despesas = Despesa.objects.filter(
        usuario=usuario,
        forma_pagamento__in=FORMAS_NO_CARTAO,
        cartao__isnull=False,
        data__lte=ultimo_dia(mes),
    ).select_related("cartao", "categoria")
    if cartao is not None:
        despesas = despesas.filter(cartao=cartao)
    despesas = [
        d
        for d in despesas
        if d.forma_pagamento != FormaPagamento.PARCELADO or d.data >= inicio_janela
    ]
    parcelas = _parcelas_por_despesa(
        [d.pk for d in despesas if d.forma_pagamento == FormaPagamento.PARCELADO]
    )
    pagas = faturas_pagas({d.cartao_id for d in despesas})

    ocorrencias = []
    for despesa in despesas:
        cartao_da_despesa = despesa.cartao
        if not cartao_vale_no_mes(cartao_da_despesa, mes):
            continue
        inicio = mes_da_fatura(cartao_da_despesa, despesa.data)
        valor = despesa.valor
        numero = None
        paga_sozinha = False
        if despesa.forma_pagamento == FormaPagamento.PARCELADO:
            numero = meses_entre(inicio, mes) + 1
            parcela = parcelas.get(despesa.pk, {}).get(numero)
            if parcela is None:
                continue
            valor = parcela.valor
            paga_sozinha = parcela.paga
        elif despesa.repeticao == Repeticao.FIXA:
            if inicio > mes or (
                despesa.encerrada_em is not None and despesa.encerrada_em < mes
            ):
                continue
        elif inicio != mes:
            continue
        _, vencimento = datas_da_fatura(cartao_da_despesa, mes)
        paga = paga_sozinha or (cartao_da_despesa.pk, mes) in pagas
        ocorrencias.append(
            OcorrenciaDespesa(
                despesa=despesa,
                mes=mes,
                data_no_mes=vencimento,
                situacao=situacao_no_cartao(paga, vencimento, hoje),
                valor=valor,
                parcela_numero=numero,
                mes_fatura=mes,
            )
        )
    return ocorrencias
