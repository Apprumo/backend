"""Visão consolidada "a receber" / "a pagar" (§8 da especificação).

Uma consulta para os empréstimos (com `amizade` já junta) e uma agregada para
os totais devolvidos — nada de recalcular por empréstimo num laço.
"""

from apps.amigos.helpers.amizades import outro_lado
from apps.emprestimos.enums.tipos import TipoEmprestimo
from apps.emprestimos.models import Emprestimo
from apps.emprestimos.services.status import (
    ZERO,
    atrasado,
    saldo_pendente,
    situacao,
    totais_devolvidos,
)


def nome_contraparte(emprestimo):
    if emprestimo.amizade_id:
        outro = outro_lado(emprestimo.amizade, emprestimo.usuario)
        if outro is not None:
            return outro.nome
    return emprestimo.nome_contato


def _item(emprestimo, total):
    return {
        "id": emprestimo.pk,
        "nome_contato": nome_contraparte(emprestimo),
        "valor_total": emprestimo.valor_total,
        "saldo_pendente": saldo_pendente(emprestimo, total),
        "situacao": situacao(emprestimo, total),
        "atrasado": atrasado(emprestimo, total=total),
        "data_prevista_devolucao": emprestimo.data_prevista_devolucao,
    }


def resumo(usuario):
    a_receber = []
    a_pagar = []
    emprestimos = list(
        Emprestimo.objects.filter(usuario=usuario, finalizado=False).select_related(
            "amizade", "amizade__solicitante", "amizade__convidado"
        )
    )
    totais = totais_devolvidos(emprestimos)
    for emprestimo in emprestimos:
        total = totais.get(emprestimo.pk, ZERO)
        if saldo_pendente(emprestimo, total) <= 0:
            continue
        item = _item(emprestimo, total)
        destino = a_receber if emprestimo.tipo == TipoEmprestimo.CONCEDIDO else a_pagar
        destino.append(item)
    return {"a_receber": a_receber, "a_pagar": a_pagar}
