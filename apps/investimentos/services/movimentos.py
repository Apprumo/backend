"""Quanto a carteira tirou do caixa no mês. Sem dependência do resumo do mês."""

from decimal import Decimal

from django.db.models import Q, Sum

from apps.financeiro.helpers.mes import ultimo_dia
from apps.investimentos.enums.tipos import TipoMovimentacaoInvestimento as Tipo
from apps.investimentos.models import MovimentacaoInvestimento

ZERO = Decimal("0.00")


def investido_no_mes(usuario, mes):
    """Aportes marcados para tirar do saldo − resgates, com data no mês (§12.6).

    Ativo excluído (cadastro errado) deixa de contar. Ativo encerrado continua
    contando: o encerramento gera um resgate no dia em que acontece. Pode dar
    negativo quando o mês teve mais resgate do que aporte (o saldo sobe).
    """
    do_mes = MovimentacaoInvestimento.objects.filter(
        investimento__usuario=usuario,
        investimento__excluido=False,
        data__gte=mes,
        data__lte=ultimo_dia(mes),
    )
    totais = do_mes.aggregate(
        aportes=Sum("valor", filter=Q(tipo=Tipo.APORTE, tira_do_saldo=True)),
        resgates=Sum("valor", filter=Q(tipo=Tipo.RESGATE)),
    )
    return (totais["aportes"] or ZERO) - (totais["resgates"] or ZERO)
