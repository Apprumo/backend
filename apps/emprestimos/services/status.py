"""Em aberto, parcial, quitado e atrasado — sempre calculados, nunca gravados
(exceto `finalizado`, que é decisão manual do usuário).

Quem já tem o total devolvido em mãos (lista com `totais_devolvidos`, ou a
soma das devoluções já carregadas) deve passá-lo em `total`, para não repetir
a mesma consulta de agregação a cada chamada (painel consolidado, listas)."""

from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

from apps.emprestimos.models import Devolucao

ZERO = Decimal("0.00")

EM_ABERTO = "em_aberto"
PARCIAL = "parcial"
QUITADO = "quitado"
FINALIZADO = "finalizado"


def total_devolvido(emprestimo, total=None):
    if total is not None:
        return total
    return emprestimo.devolucoes.aggregate(total=Sum("valor"))["total"] or ZERO


def totais_devolvidos(emprestimos):
    """`{emprestimo_id: total devolvido}` de vários empréstimos numa única consulta."""
    ids = [e.pk for e in emprestimos]
    if not ids:
        return {}
    linhas = (
        Devolucao.objects.filter(emprestimo__in=ids)
        .values("emprestimo_id")
        .annotate(total=Sum("valor"))
    )
    return {linha["emprestimo_id"]: linha["total"] or ZERO for linha in linhas}


def saldo_pendente(emprestimo, total=None):
    devolvido = total_devolvido(emprestimo, total)
    return max(emprestimo.valor_total - devolvido, ZERO)


def situacao(emprestimo, total=None):
    if emprestimo.finalizado:
        return FINALIZADO
    devolvido = total_devolvido(emprestimo, total)
    if devolvido <= ZERO:
        return EM_ABERTO
    if devolvido >= emprestimo.valor_total:
        return QUITADO
    return PARCIAL


def atrasado(emprestimo, hoje=None, total=None):
    if emprestimo.finalizado or emprestimo.data_prevista_devolucao is None:
        return False
    if saldo_pendente(emprestimo, total) <= ZERO:
        return False
    hoje = hoje or timezone.localdate()
    return emprestimo.data_prevista_devolucao < hoje
