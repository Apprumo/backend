"""Despesas que valem num mês, com a situação calculada (§4.3)."""

from dataclasses import dataclass
from datetime import date

from django.db.models import Q
from django.utils import timezone

from apps.financeiro.enums.forma_pagamento import FormaPagamento
from apps.financeiro.enums.repeticao import Repeticao
from apps.financeiro.enums.situacao_despesa import SituacaoDespesa
from apps.financeiro.helpers.mes import data_no_mes, primeiro_dia, ultimo_dia
from apps.financeiro.models import Despesa, PagamentoDespesa


@dataclass(frozen=True)
class OcorrenciaDespesa:
    despesa: Despesa
    mes: date
    data_no_mes: date
    situacao: str

    @property
    def paga(self):
        return self.situacao == SituacaoDespesa.PAGA


def filtro_do_mes(mes):
    fim = ultimo_dia(mes)
    variaveis = Q(repeticao=Repeticao.VARIAVEL, data__gte=mes, data__lte=fim)
    fixas = Q(repeticao=Repeticao.FIXA, data__lte=fim) & (
        Q(encerrada_em__isnull=True) | Q(encerrada_em__gte=mes)
    )
    return variaveis | fixas


def ocorre_no_mes(despesa, mes):
    if despesa.repeticao == Repeticao.VARIAVEL:
        return primeiro_dia(despesa.data) == mes
    if primeiro_dia(despesa.data) > mes:
        return False
    return despesa.encerrada_em is None or despesa.encerrada_em >= mes


def calcular_situacao(despesa, data, paga, hoje):
    if despesa.forma_pagamento == FormaPagamento.A_VISTA or paga:
        return SituacaoDespesa.PAGA
    if data < hoje:
        return SituacaoDespesa.ATRASADA
    return SituacaoDespesa.A_PAGAR


def ocorrencia(despesa, mes, hoje=None):
    """Uma despesa num mês em que ela vale."""
    hoje = hoje or timezone.localdate()
    data = data_no_mes(despesa.data, mes)
    paga = PagamentoDespesa.objects.filter(despesa=despesa, mes_referencia=mes).exists()
    situacao = calcular_situacao(despesa, data, paga, hoje)
    return OcorrenciaDespesa(despesa, mes, data, situacao)


def despesas_do_mes(usuario, mes, hoje=None):
    hoje = hoje or timezone.localdate()
    despesas = list(
        Despesa.objects.filter(usuario=usuario)
        .filter(filtro_do_mes(mes))
        .select_related("categoria")
    )
    pagas = set(
        PagamentoDespesa.objects.filter(
            despesa__in=[d.pk for d in despesas],
            mes_referencia=mes,
        ).values_list("despesa_id", flat=True)
    )
    ocorrencias = []
    for despesa in despesas:
        data = data_no_mes(despesa.data, mes)
        situacao = calcular_situacao(despesa, data, despesa.pk in pagas, hoje)
        ocorrencias.append(OcorrenciaDespesa(despesa, mes, data, situacao))
    ocorrencias.sort(key=lambda o: (o.data_no_mes, o.despesa.criado_em))
    return ocorrencias
