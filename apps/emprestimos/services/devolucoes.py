"""Registrar devolução e, com plano de parcelas, a cascata do excedente
(§EMP-10, EMP-11).

Sem plano de parcelas, a devolução só abate o saldo total do empréstimo. Com
plano: vai primeiro para a parcela aberta mais antiga (a "atual"); o excedente
sobre o valor acordado dela NÃO vai para a próxima parcela — é abatido da
ÚLTIMA parcela do plano que ainda tiver saldo pendente > 0. Se ela zerar,
segue para a parcela anterior a ela com saldo > 0, e assim por diante, da mais
recente para a mais antiga, até o excedente se esgotar.
"""

from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.emprestimos.models import Devolucao
from apps.emprestimos.services.status import saldo_pendente

ZERO = Decimal("0.00")


class ErroDevolucao(Exception):
    pass


def _saldo_parcela(parcela):
    return max(parcela.valor_acordado - parcela.valor_pago, ZERO)


def _marcar_se_quitada(parcela):
    if _saldo_parcela(parcela) <= ZERO:
        parcela.paga = True
        parcela.paga_em = timezone.localdate()


def _aplicar_em_parcelas(emprestimo, valor):
    parcelas = list(emprestimo.parcelas.order_by("numero"))
    if not parcelas:
        return
    restante = valor
    atual = next((p for p in parcelas if not p.paga), None)
    if atual is not None:
        abate = min(_saldo_parcela(atual), restante)
        if abate > ZERO:
            atual.valor_pago += abate
            restante -= abate
        _marcar_se_quitada(atual)
        atual.save()
    if restante > ZERO:
        for parcela in reversed(parcelas):
            if atual is not None and parcela.pk == atual.pk:
                continue
            saldo = _saldo_parcela(parcela)
            if saldo <= ZERO:
                continue
            abate = min(saldo, restante)
            parcela.valor_pago += abate
            restante -= abate
            _marcar_se_quitada(parcela)
            parcela.save()
            if restante <= ZERO:
                break


def registrar_devolucao(emprestimo, valor, data, por=None):
    if emprestimo.finalizado:
        raise ErroDevolucao("Este empréstimo está finalizado.")
    if valor <= ZERO:
        raise ErroDevolucao("O valor precisa ser maior que zero.")
    pendente = saldo_pendente(emprestimo)
    if valor > pendente:
        raise ErroDevolucao(f"O valor passa do saldo pendente (R$ {pendente:.2f}).")
    with transaction.atomic():
        devolucao = Devolucao.objects.create(
            emprestimo=emprestimo,
            valor=valor,
            data=data,
            criado_por=por,
        )
        _aplicar_em_parcelas(emprestimo, valor)
    return devolucao
