"""Aporte, resgate e exclusão com devolução (§10.4, §10.6).

Aporte não pode passar do saldo disponível do mês (o saldo atual do resumo, que já
desconta o que foi guardado). Resgate não pode passar do guardado.
"""

from decimal import Decimal

from django.utils import timezone

from apps.financeiro.helpers.mes import primeiro_dia
from apps.financeiro.services.resumo_mes import calcular_resumo
from apps.objetivos.enums.tipos import OrigemMovimentacao, TipoMovimentacao
from apps.objetivos.models import ItemPlanoGuardar, MovimentacaoObjetivo
from apps.objetivos.services.movimentos import guardado

ZERO = Decimal("0.00")


class ErroObjetivo(Exception):
    """Regra de negócio recusada. A mensagem vai para o usuário."""


def _reais(valor):
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def saldo_disponivel(usuario, data, devolver=ZERO):
    """Saldo atual do mês da `data`, somando de volta um aporte que vai ser trocado."""
    return calcular_resumo(usuario, primeiro_dia(data))["saldo_atual"] + devolver


def aportar(
    objetivo,
    valor,
    data=None,
    por=None,
    origem=OrigemMovimentacao.MANUAL,
    devolver=ZERO,
    tira_do_saldo=True,
):
    """`tira_do_saldo` falso: dinheiro que já estava guardado (não confere saldo)."""
    data = data or timezone.localdate()
    if tira_do_saldo:
        disponivel = saldo_disponivel(objetivo.usuario_id, data, devolver)
        if valor > disponivel:
            raise ErroObjetivo(
                "O valor passa do saldo disponível do mês "
                f"({_reais(max(disponivel, ZERO))}). Se o dinheiro já estava "
                'guardado antes, marque "Já estava guardado".'
            )
    else:
        origem = OrigemMovimentacao.SALDO_INICIAL
    return MovimentacaoObjetivo.objects.create(
        objetivo=objetivo,
        tipo=TipoMovimentacao.APORTE,
        valor=valor,
        data=data,
        origem=origem,
        tira_do_saldo=tira_do_saldo,
        criado_por=por,
    )


def resgatar(objetivo, valor, data=None, por=None):
    total = guardado(objetivo)
    if valor > total:
        raise ErroObjetivo(f"O valor passa do que está guardado ({_reais(total)}).")
    return MovimentacaoObjetivo.objects.create(
        objetivo=objetivo,
        tipo=TipoMovimentacao.RESGATE,
        valor=valor,
        data=data or timezone.localdate(),
        criado_por=por,
    )


def excluir_objetivo(objetivo, por=None):
    """Devolve o guardado ao saldo do mês da exclusão e mantém o histórico."""
    total = guardado(objetivo)
    if total > ZERO:
        MovimentacaoObjetivo.objects.create(
            objetivo=objetivo,
            tipo=TipoMovimentacao.RESGATE,
            valor=total,
            data=timezone.localdate(),
            origem=OrigemMovimentacao.EXCLUSAO,
            criado_por=por,
        )
    for item in ItemPlanoGuardar.objects.filter(objetivo=objetivo):
        item.excluir_logicamente(por=por)
    objetivo.excluir_logicamente(por=por)
    return total
