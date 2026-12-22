"""Plano de parcelas do empréstimo (§EMP-09) — mesmo padrão de divisão de
`apps.parcelamentos`: total ÷ n truncado, diferença de centavos na última."""

from decimal import ROUND_DOWN, Decimal

from apps.emprestimos.models import Parcela

CENTAVO = Decimal("0.01")
QUANTIDADE_MINIMA = 2
QUANTIDADE_MAXIMA = 48


def gerar_parcelas(emprestimo, quantidade, por=None):
    valor_parcela = (emprestimo.valor_total / quantidade).quantize(
        CENTAVO, rounding=ROUND_DOWN
    )
    soma = Decimal("0.00")
    criadas = []
    for numero in range(1, quantidade + 1):
        if numero < quantidade:
            valor = valor_parcela
        else:
            valor = emprestimo.valor_total - soma
        soma += valor
        criadas.append(
            Parcela.objects.create(
                emprestimo=emprestimo,
                numero=numero,
                valor_acordado=valor,
                criado_por=por,
            )
        )
    return criadas
