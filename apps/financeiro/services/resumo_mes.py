"""Totais e saldos do mês (docs/calculos_financeiro.md). Única fonte destes números.

Guardado no mês = aportes − resgates dos objetivos com data no mês (§10.4).
Vale (VA/VR): rendas e despesas no vale ficam num saldo à parte (§4.4, §6.3).
Investido no mês = aportes marcados para tirar do saldo − resgates da carteira (§12.6).
Comprometido = despesas não pagas do mês + parcelas de faturas futuras em aberto.
Nas próximas a pagar, o que é do cartão aparece agrupado por fatura; a parte numa
despesa de amigo vem com tipo `amigo`.
"""

from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from apps.financeiro.enums.forma_pagamento import FormaPagamento
from apps.financeiro.enums.situacao_despesa import SituacaoDespesa
from apps.financeiro.helpers.mes import formatar_mes
from apps.financeiro.services.despesas_do_mes import despesas_do_mes
from apps.financeiro.services.rendas_do_mes import rendas_do_mes
from apps.investimentos.services.movimentos import (
    investido_no_mes as calcular_investido,
)
from apps.objetivos.services.movimentos import guardado_no_mes as calcular_guardado
from apps.parcelamentos.services.parcelas import parcelas_futuras_em_aberto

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
        atual[1] += item.valor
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


def _no_vale(ocorrencia):
    return ocorrencia.despesa.forma_pagamento == FormaPagamento.VALE


def calcular_resumo(usuario, mes, hoje=None, parcelas_pre_carregadas=None):
    hoje = hoje or timezone.localdate()
    todas = despesas_do_mes(usuario, mes, hoje)
    todas_rendas = rendas_do_mes(usuario, mes)
    # O vale (VA/VR) tem saldo próprio: não entra nos totais nem no saldo da conta.
    ocorrencias = [o for o in todas if not _no_vale(o)]
    rendas = [r for r in todas_rendas if not r.no_vale]
    vale_rendas = sum((r.valor for r in todas_rendas if r.no_vale), ZERO)
    vale_despesas = sum((o.valor for o in todas if _no_vale(o)), ZERO)

    total_rendas = sum((renda.valor for renda in rendas), ZERO)
    total_despesas = sum((item.valor for item in ocorrencias), ZERO)
    despesas_pagas = sum(
        (item.valor for item in ocorrencias if item.paga),
        ZERO,
    )
    despesas_atrasadas = sum(
        (
            item.valor
            for item in ocorrencias
            if item.situacao == SituacaoDespesa.ATRASADA
        ),
        ZERO,
    )
    despesas_a_pagar = total_despesas - despesas_pagas
    guardado_no_mes = calcular_guardado(usuario, mes)
    investido_no_mes = calcular_investido(usuario, mes)

    saldo_atual = total_rendas - despesas_pagas - guardado_no_mes - investido_no_mes
    saldo_previsto = total_rendas - total_despesas - guardado_no_mes - investido_no_mes

    comprometido = despesas_a_pagar + parcelas_futuras_em_aberto(
        usuario, mes, parcelas_pre_carregadas
    )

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
        "comprometido": dinheiro(comprometido),
        "quantidade_despesas": len(todas),
        "quantidade_rendas": len(todas_rendas),
        "vale": {
            "rendas": dinheiro(vale_rendas),
            "despesas": dinheiro(vale_despesas),
            "saldo": dinheiro(vale_rendas - vale_despesas),
        },
        # Gastos por categoria juntam conta e vale: mostram para onde foi tudo.
        "gastos_por_categoria": _gastos_por_categoria(
            todas, total_despesas + vale_despesas
        ),
        "proximas_a_pagar": _proximas(ocorrencias),
    }


def _proximas(ocorrencias):
    """Não pagas do mês, por data; o que é do cartão vira uma linha por fatura."""
    linhas = []
    faturas = {}
    for item in ocorrencias:
        if item.paga:
            continue
        cartao = item.despesa.cartao
        if cartao is None:
            linhas.append(
                {
                    "tipo": "amigo" if item.de_amigo else "despesa",
                    "id": item.despesa.pk,
                    "descricao": item.despesa.descricao,
                    "valor": item.valor,
                    "data_no_mes": item.data_no_mes,
                    "situacao": item.situacao,
                }
            )
            continue
        fatura = faturas.get(cartao.pk)
        if fatura is None:
            fatura = {
                "tipo": "fatura",
                "id": cartao.pk,
                "descricao": f"Fatura {cartao.nome}",
                "valor": ZERO,
                "data_no_mes": item.data_no_mes,
                "situacao": item.situacao,
            }
            faturas[cartao.pk] = fatura
            linhas.append(fatura)
        fatura["valor"] += item.valor
        if item.situacao == SituacaoDespesa.ATRASADA:
            fatura["situacao"] = SituacaoDespesa.ATRASADA
    linhas.sort(key=lambda linha: linha["data_no_mes"])
    for linha in linhas:
        linha["valor"] = dinheiro(linha["valor"])
    return linhas[:QUANTIDADE_PROXIMAS]
