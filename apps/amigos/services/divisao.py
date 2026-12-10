"""Partes de uma despesa compartilhada (§7.3). Única fonte destes números.

2 casas, ROUND_HALF_UP; a soma das partes é sempre o total. Na % da renda, os
participantes só veem percentuais, nunca a renda dos outros.
"""

from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

from apps.amigos.enums.tipos import FormaDivisao
from apps.amigos.helpers.amizades import outro_lado
from apps.financeiro.enums.forma_pagamento import FORMAS_NO_CARTAO
from apps.financeiro.helpers.mes import formatar_mes, primeiro_dia
from apps.financeiro.services.rendas_do_mes import rendas_do_mes

ZERO = Decimal("0.00")
CENTAVO = Decimal("0.01")
CEM = Decimal("100")


class ErroDivisao(Exception):
    """Divisão recusada. `campo` diz onde mostrar a mensagem."""

    def __init__(self, mensagem, campo="divisao"):
        super().__init__(mensagem)
        self.campo = campo


def _truncar(valor):
    return valor.quantize(CENTAVO, rounding=ROUND_DOWN)


def _arredondar(valor):
    return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def _iguais(total, quantidade):
    parte = _truncar(total / quantidade)
    return parte, total - parte * quantidade


def calcular_partes(
    total,
    divisao,
    lancador,
    amizades,
    partes_informadas=None,
    data=None,
    forma_pagamento=None,
):
    """`{"sua_parte", "partes": [{amizade, participante, valor, percentual}]}`."""
    if not amizades:
        raise ErroDivisao("Escolha pelo menos um amigo.", "amigos")
    amigos = [(a, outro_lado(a, lancador)) for a in amizades]
    if divisao == FormaDivisao.IGUAL:
        parte, _ = _iguais(total, len(amigos) + 1)
        partes = [(a, u, parte, None) for a, u in amigos]
        sua_parte = total - parte * len(amigos)
    elif divisao == FormaDivisao.AMIGO:
        if forma_pagamento not in FORMAS_NO_CARTAO:
            raise ErroDivisao("Compra do amigo só vale para despesa no cartão.")
        parte, sobra = _iguais(total, len(amigos))
        partes = [
            (a, u, parte + (sobra if i == len(amigos) - 1 else ZERO), None)
            for i, (a, u) in enumerate(amigos)
        ]
        sua_parte = ZERO
    elif divisao == FormaDivisao.VALOR:
        informadas = partes_informadas or {}
        partes = []
        for a, u in amigos:
            valor = informadas.get(a.pk)
            if valor is None:
                raise ErroDivisao(f"Informe a parte de {u.nome}.", "partes")
            if valor < ZERO:
                raise ErroDivisao("Nenhuma parte pode ser negativa.", "partes")
            partes.append((a, u, valor, None))
        sua_parte = total - sum((p[2] for p in partes), ZERO)
        if sua_parte < ZERO:
            raise ErroDivisao("As partes dos amigos passam do total.", "partes")
    elif divisao == FormaDivisao.RENDA:
        mes = primeiro_dia(data)
        pessoas = [(None, lancador)] + amigos
        rendas = []
        for _, u in pessoas:
            renda = sum((r.valor for r in rendas_do_mes(u, mes)), ZERO)
            if renda <= ZERO:
                quem = "Você não tem" if u.pk == lancador.pk else f"{u.nome} não tem"
                raise ErroDivisao(
                    f"{quem} renda em {formatar_mes(mes)}: a divisão por % da renda "
                    "precisa da renda de todos no mês da despesa."
                )
            rendas.append(renda)
        soma = sum(rendas, ZERO)
        partes = []
        for (a, u), renda in zip(amigos, rendas[1:], strict=True):
            valor = _arredondar(total * renda / soma)
            partes.append((a, u, valor, _arredondar(renda * CEM / soma)))
        sua_parte = total - sum((p[2] for p in partes), ZERO)
    else:
        raise ErroDivisao("Forma de divisão inválida.")
    return {
        "sua_parte": sua_parte,
        "partes": [
            {"amizade": a, "participante": u, "valor": valor, "percentual": pct}
            for a, u, valor, pct in partes
        ],
    }
