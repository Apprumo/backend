"""Em aberto, parcial, quitado e atrasado — sempre calculados, nunca gravados
(exceto `finalizado`, que é decisão manual do usuário)."""

from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

ZERO = Decimal("0.00")

EM_ABERTO = "em_aberto"
PARCIAL = "parcial"
QUITADO = "quitado"
FINALIZADO = "finalizado"


def total_devolvido(emprestimo):
    return emprestimo.devolucoes.aggregate(total=Sum("valor"))["total"] or ZERO


def saldo_pendente(emprestimo):
    return max(emprestimo.valor_total - total_devolvido(emprestimo), ZERO)


def situacao(emprestimo):
    if emprestimo.finalizado:
        return FINALIZADO
    devolvido = total_devolvido(emprestimo)
    if devolvido <= ZERO:
        return EM_ABERTO
    if devolvido >= emprestimo.valor_total:
        return QUITADO
    return PARCIAL


def atrasado(emprestimo, hoje=None):
    if emprestimo.finalizado or emprestimo.data_prevista_devolucao is None:
        return False
    if saldo_pendente(emprestimo) <= ZERO:
        return False
    hoje = hoje or timezone.localdate()
    return emprestimo.data_prevista_devolucao < hoje
