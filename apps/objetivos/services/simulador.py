"""Simulador (§11.2): renda × percentual por objetivo. Nada é salvo."""

from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from apps.financeiro.helpers.mes import formatar_mes, primeiro_dia, somar_meses
from apps.financeiro.services.resumo_mes import calcular_resumo
from apps.objetivos.services.calculos import dinheiro, meses_para_terminar
from apps.objetivos.services.consultas import objetivos_detalhados

ZERO = Decimal("0.00")
CEM = Decimal("100")


def simular(usuario, itens, renda=None, hoje=None):
    """`itens`: `[(objetivo, percentual)]`. `renda` vazia = rendas do mês atual."""
    hoje = hoje or timezone.localdate()
    mes = primeiro_dia(hoje)
    resumo = calcular_resumo(usuario, mes, hoje)
    if renda is None:
        renda = resumo["total_rendas"]
    sobra = resumo["total_rendas"] - resumo["total_despesas"]
    lista = [objetivo for objetivo, _ in itens]
    detalhes = {d["id"]: d for d in objetivos_detalhados(usuario, hoje, lista)}
    linhas = []
    total = ZERO
    for objetivo, percentual in itens:
        detalhe = detalhes[objetivo.pk]
        valor = (renda * percentual / CEM).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        total += valor
        meses = meses_para_terminar(detalhe["falta"], valor)
        termina = formatar_mes(somar_meses(mes, meses)) if meses is not None else None
        no_prazo = None
        if objetivo.data_alvo is not None:
            no_prazo = (
                meses is not None and somar_meses(mes, meses) <= objetivo.data_alvo
            )
        linhas.append(
            {
                "objetivo": {"id": objetivo.pk, "nome": objetivo.nome},
                "percentual": percentual,
                "valor_mes": valor,
                "termina_em": termina,
                "no_prazo": no_prazo,
            }
        )
    return {
        "renda": dinheiro(renda),
        "sobra_do_mes": dinheiro(sobra),
        "total": dinheiro(total),
        "passa_da_sobra": total > sobra,
        "itens": linhas,
    }
