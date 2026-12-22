from apps.comum.helpers.para_json import para_json
from apps.emprestimos.models import Emprestimo
from apps.emprestimos.services.resumo import nome_contraparte
from apps.emprestimos.services.status import (
    atrasado,
    saldo_pendente,
    situacao,
    total_devolvido,
)


def buscar_emprestimo(usuario, pk):
    return Emprestimo.objects.filter(usuario=usuario, pk=pk).first()


def detalhar(emprestimo):
    parcelas = [
        {
            "numero": p.numero,
            "valor_acordado": p.valor_acordado,
            "valor_pago": p.valor_pago,
            "paga": p.paga,
            "paga_em": p.paga_em,
        }
        for p in emprestimo.parcelas.order_by("numero")
    ]
    devolucoes = [
        {"id": d.pk, "valor": d.valor, "data": d.data}
        for d in emprestimo.devolucoes.order_by("data", "criado_em")
    ]
    return para_json(
        {
            "id": emprestimo.pk,
            "tipo": emprestimo.tipo,
            "amizade": emprestimo.amizade_id,
            "nome_contato": nome_contraparte(emprestimo),
            "valor_total": emprestimo.valor_total,
            "valor_devolvido": total_devolvido(emprestimo),
            "saldo_pendente": saldo_pendente(emprestimo),
            "situacao": situacao(emprestimo),
            "atrasado": atrasado(emprestimo),
            "data": emprestimo.data,
            "data_prevista_devolucao": emprestimo.data_prevista_devolucao,
            "observacao": emprestimo.observacao,
            "finalizado": emprestimo.finalizado,
            "parcelas": parcelas,
            "devolucoes": devolucoes,
            "criado_em": emprestimo.criado_em,
        }
    )
