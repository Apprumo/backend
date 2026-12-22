"""Visão consolidada "a receber" / "a pagar" (§8 da especificação)."""

from apps.amigos.helpers.amizades import outro_lado
from apps.emprestimos.enums.tipos import TipoEmprestimo
from apps.emprestimos.models import Emprestimo
from apps.emprestimos.services.status import atrasado, saldo_pendente, situacao


def nome_contraparte(emprestimo):
    if emprestimo.amizade_id:
        outro = outro_lado(emprestimo.amizade, emprestimo.usuario)
        if outro is not None:
            return outro.nome
    return emprestimo.nome_contato


def _item(emprestimo):
    return {
        "id": emprestimo.pk,
        "nome_contato": nome_contraparte(emprestimo),
        "valor_total": emprestimo.valor_total,
        "saldo_pendente": saldo_pendente(emprestimo),
        "situacao": situacao(emprestimo),
        "atrasado": atrasado(emprestimo),
        "data_prevista_devolucao": emprestimo.data_prevista_devolucao,
    }


def resumo(usuario):
    a_receber = []
    a_pagar = []
    for emprestimo in Emprestimo.objects.filter(usuario=usuario, finalizado=False):
        if saldo_pendente(emprestimo) <= 0:
            continue
        item = _item(emprestimo)
        destino = a_receber if emprestimo.tipo == TipoEmprestimo.CONCEDIDO else a_pagar
        destino.append(item)
    return {"a_receber": a_receber, "a_pagar": a_pagar}
