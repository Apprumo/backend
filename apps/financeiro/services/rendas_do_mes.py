"""Rendas que valem num mês (§6.2): a extra só no mês dela; a fixa dele em diante."""

from django.db.models import Q

from apps.financeiro.enums.tipo_renda import TipoRenda
from apps.financeiro.models import Renda


def filtro_do_mes(mes):
    extras = Q(tipo=TipoRenda.EXTRA, mes_referencia=mes)
    fixas = Q(tipo=TipoRenda.FIXA, mes_referencia__lte=mes) & (
        Q(encerrada_em__isnull=True) | Q(encerrada_em__gte=mes)
    )
    return extras | fixas


def rendas_do_mes(usuario, mes):
    return list(Renda.objects.filter(usuario=usuario).filter(filtro_do_mes(mes)))
