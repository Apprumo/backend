"""Despesas que valem num mês, com o valor do mês e a situação calculada (§4.3).

- À vista, conta a pagar e no vale: no mês da data (variável) ou todo mês (fixa).
- No cartão: no mês da fatura em que a compra cai (§8.2); a fixa, em toda fatura.
- Parcelado: cada parcela no mês da fatura dela (§5.2), com o valor da parcela.
- Compartilhada: só a parte de quem lançou depois de reconhecida; as partes do
  usuário em despesas de amigos entram como a pagar ao amigo (§7.4).
"""

from django.db.models import Q
from django.utils import timezone

from apps.amigos.services.compartilhamento import aplicar_nas_ocorrencias
from apps.cartoes.services.lancamentos import lancamentos_do_mes
from apps.financeiro.enums.forma_pagamento import FORMAS_PAGAS_NA_HORA, FormaPagamento
from apps.financeiro.enums.repeticao import Repeticao
from apps.financeiro.enums.situacao_despesa import SituacaoDespesa
from apps.financeiro.helpers.mes import data_no_mes, primeiro_dia, ultimo_dia
from apps.financeiro.helpers.ocorrencia import OcorrenciaDespesa
from apps.financeiro.models import Despesa, PagamentoDespesa

FORMAS_FORA_DO_CARTAO = (
    FormaPagamento.A_VISTA,
    FormaPagamento.CONTA_A_PAGAR,
    FormaPagamento.VALE,
)

__all__ = [
    "OcorrenciaDespesa",
    "calcular_situacao",
    "despesas_do_mes",
    "filtro_do_mes",
    "ocorre_no_mes",
    "ocorrencia",
]


def filtro_do_mes(mes):
    fim = ultimo_dia(mes)
    variaveis = Q(repeticao=Repeticao.VARIAVEL, data__gte=mes, data__lte=fim)
    fixas = Q(repeticao=Repeticao.FIXA, data__lte=fim) & (
        Q(encerrada_em__isnull=True) | Q(encerrada_em__gte=mes)
    )
    return Q(forma_pagamento__in=FORMAS_FORA_DO_CARTAO) & (variaveis | fixas)


def ocorre_no_mes(despesa, mes):
    if despesa.repeticao == Repeticao.VARIAVEL:
        return primeiro_dia(despesa.data) == mes
    if primeiro_dia(despesa.data) > mes:
        return False
    return despesa.encerrada_em is None or despesa.encerrada_em >= mes


def calcular_situacao(despesa, data, paga, hoje):
    if despesa.forma_pagamento in FORMAS_PAGAS_NA_HORA or paga:
        return SituacaoDespesa.PAGA
    if data < hoje:
        return SituacaoDespesa.ATRASADA
    return SituacaoDespesa.A_PAGAR


def ocorrencia(despesa, mes, hoje=None):
    """Uma despesa à vista ou conta a pagar num mês em que ela vale."""
    hoje = hoje or timezone.localdate()
    data = data_no_mes(despesa.data, mes)
    paga = PagamentoDespesa.objects.filter(despesa=despesa, mes_referencia=mes).exists()
    situacao = calcular_situacao(despesa, data, paga, hoje)
    return OcorrenciaDespesa(despesa, mes, data, situacao, despesa.valor)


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
        ocorrencias.append(
            OcorrenciaDespesa(despesa, mes, data, situacao, despesa.valor)
        )
    ocorrencias.extend(lancamentos_do_mes(usuario, mes, hoje))
    ocorrencias = aplicar_nas_ocorrencias(usuario, mes, hoje, ocorrencias)
    ocorrencias.sort(key=lambda o: (o.data_no_mes, o.despesa.criado_em))
    return ocorrencias
