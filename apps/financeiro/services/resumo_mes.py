"""Totais e saldos do mês (docs/calculos_financeiro.md). Única fonte destes números.

Guardado no mês e investido no mês são zero até as Fases 3 e 4 existirem; o
comprometido do MVP são as despesas não pagas do mês (sem parcelas futuras ainda).
"""

from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from apps.financeiro.enums.situacao_despesa import SituacaoDespesa
from apps.financeiro.helpers.mes import formatar_mes
from apps.financeiro.services.despesas_do_mes import despesas_do_mes
from apps.financeiro.services.rendas_do_mes import rendas_do_mes

ZERO = Decimal("0.00")
CEM = Decimal("100.0")
QUANTIDADE_PROXIMAS = 5


def dinheiro(valor):
    return Decimal(valor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _percentual(parte, total):
    if total == ZERO:
        return Decimal("0.0")
    return (parte * CEM / total).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def _gastos_por_categoria(ocorrencias, total_despesas):
    por_categoria = {}
    for item in ocorrencias:
        categoria = item.despesa.categoria
        atual = por_categoria.setdefault(categoria.pk, [categoria, ZERO])
        atual[1] += item.despesa.valor
    linhas = sorted(por_categoria.values(), key=lambda par: (-par[1], par[0].nome))
    resultado = []
    acumulado = Decimal("0.0")
    for indice, (categoria, total) in enumerate(linhas):
        if indice == len(linhas) - 1 and total_despesas > ZERO:
            # O último fecha 100%, para a soma das porcentagens não sair 99,9 ou 100,1.
            percentual = CEM - acumulado
        else:
            percentual = _percentual(total, total_despesas)
            acumulado += percentual
        resultado.append(
            {
                "categoria": {"id": categoria.pk, "nome": categoria.nome},
                "total": dinheiro(total),
                "percentual": percentual,
            }
        )
    return resultado


def calcular_resumo(usuario, mes, hoje=None):
    hoje = hoje or timezone.localdate()
    ocorrencias = despesas_do_mes(usuario, mes, hoje)
    rendas = rendas_do_mes(usuario, mes)

    total_rendas = sum((renda.valor for renda in rendas), ZERO)
    total_despesas = sum((item.despesa.valor for item in ocorrencias), ZERO)
    despesas_pagas = sum(
        (item.despesa.valor for item in ocorrencias if item.paga),
        ZERO,
    )
    despesas_atrasadas = sum(
        (
            item.despesa.valor
            for item in ocorrencias
            if item.situacao == SituacaoDespesa.ATRASADA
        ),
        ZERO,
    )
    despesas_a_pagar = total_despesas - despesas_pagas
    guardado_no_mes = ZERO
    investido_no_mes = ZERO

    saldo_atual = total_rendas - despesas_pagas - guardado_no_mes - investido_no_mes
    saldo_previsto = (
        total_rendas - total_despesas - guardado_no_mes - investido_no_mes
    )

    proximas = [item for item in ocorrencias if not item.paga][:QUANTIDADE_PROXIMAS]

    return {
        "mes": formatar_mes(mes),
        "total_rendas": dinheiro(total_rendas),
        "total_despesas": dinheiro(total_despesas),
        "despesas_pagas": dinheiro(despesas_pagas),
        "despesas_a_pagar": dinheiro(despesas_a_pagar),
        "despesas_atrasadas": dinheiro(despesas_atrasadas),
        "guardado_no_mes": dinheiro(guardado_no_mes),
        "investido_no_mes": dinheiro(investido_no_mes),
        "saldo_atual": dinheiro(saldo_atual),
        "saldo_previsto": dinheiro(saldo_previsto),
        "comprometido": dinheiro(despesas_a_pagar),
        "quantidade_despesas": len(ocorrencias),
        "quantidade_rendas": len(rendas),
        "gastos_por_categoria": _gastos_por_categoria(ocorrencias, total_despesas),
        "proximas_a_pagar": [
            {
                "id": item.despesa.pk,
                "descricao": item.despesa.descricao,
                "valor": dinheiro(item.despesa.valor),
                "data_no_mes": item.data_no_mes,
                "situacao": item.situacao,
            }
            for item in proximas
        ],
    }
