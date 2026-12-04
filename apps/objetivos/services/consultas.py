"""Objetivos do usuário já com os números calculados (uma ida ao banco por tabela)."""

from django.utils import timezone

from apps.objetivos.models import ItemPlanoGuardar, Objetivo
from apps.objetivos.services.calculos import ZERO, detalhar, gastos_fixos_atuais
from apps.objetivos.services.movimentos import guardados_por_objetivo


def valores_planejados(usuario):
    """`{objetivo_id: valor do guardar todo mês}`."""
    return {
        item.objetivo_id: item.valor_planejado
        for item in ItemPlanoGuardar.objects.filter(plano__usuario=usuario)
    }


def objetivos_detalhados(usuario, hoje=None, objetivos=None):
    hoje = hoje or timezone.localdate()
    if objetivos is None:
        objetivos = list(Objetivo.objects.filter(usuario=usuario))
    guardados = guardados_por_objetivo([o.pk for o in objetivos])
    planejados = valores_planejados(usuario)
    gastos = gastos_fixos_atuais(usuario, hoje)
    return [
        detalhar(
            objetivo,
            guardados.get(objetivo.pk, ZERO),
            gastos,
            planejados.get(objetivo.pk),
            hoje,
        )
        for objetivo in objetivos
    ]


def objetivo_detalhado(objetivo, hoje=None):
    return objetivos_detalhados(objetivo.usuario_id, hoje, [objetivo])[0]
