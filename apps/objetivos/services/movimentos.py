"""Somas das movimentações dos objetivos. Sem dependência do resumo do mês."""

from decimal import Decimal

from django.db.models import Case, DecimalField, F, Sum, When

from apps.financeiro.helpers.mes import ultimo_dia
from apps.objetivos.enums.tipos import TipoMovimentacao
from apps.objetivos.models import MovimentacaoObjetivo

ZERO = Decimal("0.00")

_SINAL = Case(
    When(tipo=TipoMovimentacao.APORTE, then=F("valor")),
    default=-F("valor"),
    output_field=DecimalField(max_digits=16, decimal_places=2),
)


def guardados_por_objetivo(ids):
    """`{objetivo_id: aportes − resgates}`."""
    linhas = (
        MovimentacaoObjetivo.objects.filter(objetivo__in=list(ids))
        .values("objetivo_id")
        .annotate(total=Sum(_SINAL))
    )
    return {linha["objetivo_id"]: linha["total"] or ZERO for linha in linhas}


def guardado(objetivo):
    return guardados_por_objetivo([objetivo.pk]).get(objetivo.pk, ZERO)


def guardado_no_mes(usuario, mes):
    """Aportes − resgates com data no mês (§10.4), inclusive de objetivos excluídos.

    A exclusão gera um resgate no dia em que acontece, então o histórico fecha.
    O que já estava guardado antes (aporte com `tira_do_saldo` falso) não conta.
    """
    total = (
        MovimentacaoObjetivo.objects.filter(
            objetivo__usuario=usuario,
            data__gte=mes,
            data__lte=ultimo_dia(mes),
        )
        .exclude(tipo=TipoMovimentacao.APORTE, tira_do_saldo=False)
        .aggregate(total=Sum(_SINAL))["total"]
    )
    return total or ZERO
