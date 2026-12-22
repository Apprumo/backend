from decimal import Decimal

from apps.comum.helpers.para_json import para_json
from apps.emprestimos.models import Emprestimo
from apps.emprestimos.services.resumo import nome_contraparte
from apps.emprestimos.services.status import (
    atrasado,
    saldo_pendente,
    situacao,
    total_devolvido,
)

ZERO = Decimal("0.00")


def buscar_emprestimo(usuario, pk):
    return Emprestimo.objects.filter(usuario=usuario, pk=pk).first()


def detalhar(emprestimo):
    # `.all()` (não `.order_by(...)`) para aproveitar o `prefetch_related` da
    # listagem quando ele existe; a ordem já vem do `Meta.ordering` do modelo,
    # que é a mesma que se pedia aqui explicitamente.
    parcelas_carregadas = list(emprestimo.parcelas.all())
    devolucoes_carregadas = list(emprestimo.devolucoes.all())
    parcelas = [
        {
            "numero": p.numero,
            "valor_acordado": p.valor_acordado,
            "valor_pago": p.valor_pago,
            "paga": p.paga,
            "paga_em": p.paga_em,
        }
        for p in parcelas_carregadas
    ]
    devolucoes = [
        {"id": d.pk, "valor": d.valor, "data": d.data} for d in devolucoes_carregadas
    ]
    total = sum((d.valor for d in devolucoes_carregadas), ZERO)
    return para_json(
        {
            "id": emprestimo.pk,
            "tipo": emprestimo.tipo,
            "amizade": emprestimo.amizade_id,
            "nome_contato": nome_contraparte(emprestimo),
            "valor_total": emprestimo.valor_total,
            "valor_devolvido": total_devolvido(emprestimo, total),
            "saldo_pendente": saldo_pendente(emprestimo, total),
            "situacao": situacao(emprestimo, total),
            "atrasado": atrasado(emprestimo, total=total),
            "data": emprestimo.data,
            "data_prevista_devolucao": emprestimo.data_prevista_devolucao,
            "observacao": emprestimo.observacao,
            "finalizado": emprestimo.finalizado,
            "parcelas": parcelas,
            "devolucoes": devolucoes,
            "criado_em": emprestimo.criado_em,
        }
    )
