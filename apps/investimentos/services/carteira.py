"""Resultado, rentabilidade e distribuição da carteira (§12.4, §12.7).

Tudo em 2 casas, ROUND_HALF_UP. Rentabilidade e distribuição em porcentagem.
"""

from decimal import ROUND_HALF_UP, Decimal

from apps.investimentos.enums.tipos import StatusAtivo, TipoAtivo
from apps.investimentos.models import Investimento

ZERO = Decimal("0.00")
CEM = Decimal("100.00")
DUAS_CASAS = Decimal("0.01")


def dinheiro(valor):
    return Decimal(valor).quantize(DUAS_CASAS, rounding=ROUND_HALF_UP)


def rentabilidade(aplicado, atual):
    """`(atual − aplicado) / aplicado × 100`; zero se nada aplicado."""
    if aplicado <= ZERO:
        return ZERO
    return dinheiro((atual - aplicado) * CEM / aplicado)


def detalhar(ativo):
    resultado = ativo.valor_atual - ativo.valor_aplicado
    return {
        "id": ativo.pk,
        "nome": ativo.nome,
        "tipo": ativo.tipo,
        "instituicao": ativo.instituicao,
        "valor_aplicado": dinheiro(ativo.valor_aplicado),
        "valor_atual": dinheiro(ativo.valor_atual),
        "resultado": dinheiro(resultado),
        "rentabilidade": rentabilidade(ativo.valor_aplicado, ativo.valor_atual),
        "quantidade": ativo.quantidade,
        "data_aplicacao_inicial": ativo.data_aplicacao_inicial,
        "observacao": ativo.observacao,
        "status": ativo.status,
        "criado_em": ativo.criado_em,
    }


def _distribuir(grupos, total):
    """`[(chave, nome, valor)]` → linhas com percentual; o último fecha 100%."""
    linhas = sorted(
        (g for g in grupos if g[2] > ZERO),
        key=lambda g: (-g[2], g[1].lower()),
    )
    resultado = []
    acumulado = ZERO
    for indice, (chave, nome, valor) in enumerate(linhas):
        if indice == len(linhas) - 1:
            percentual = CEM - acumulado
        else:
            percentual = dinheiro(valor * CEM / total)
            acumulado += percentual
        resultado.append(
            {
                "chave": str(chave),
                "nome": nome,
                "valor": dinheiro(valor),
                "percentual": percentual,
            }
        )
    return resultado


def _somar_por(ativos, chave, nome):
    grupos = {}
    for ativo in ativos:
        atual = grupos.setdefault(chave(ativo), [nome(ativo), ZERO])
        atual[1] += ativo.valor_atual
    return [(c, n, v) for c, (n, v) in grupos.items()]


def patrimonio_investido(usuario):
    """Soma do valor atual dos ativos `ativo` (§12.5). Não entra no saldo."""
    ativos = Investimento.objects.filter(usuario=usuario, status=StatusAtivo.ATIVO)
    return dinheiro(sum((a.valor_atual for a in ativos), ZERO))


def demonstrativo(usuario):
    ativos = list(
        Investimento.objects.filter(usuario=usuario, status=StatusAtivo.ATIVO)
    )
    aplicado = sum((a.valor_aplicado for a in ativos), ZERO)
    atual = sum((a.valor_atual for a in ativos), ZERO)
    rotulos = dict(TipoAtivo.choices)
    if atual > ZERO:
        distribuicao = {
            "tipo": _distribuir(
                _somar_por(ativos, lambda a: a.tipo, lambda a: rotulos[a.tipo]),
                atual,
            ),
            "ativo": _distribuir(
                _somar_por(ativos, lambda a: a.pk, lambda a: a.nome), atual
            ),
            "instituicao": _distribuir(
                _somar_por(
                    ativos,
                    lambda a: a.instituicao.strip().lower(),
                    lambda a: a.instituicao.strip(),
                ),
                atual,
            ),
        }
    else:
        distribuicao = {"tipo": [], "ativo": [], "instituicao": []}
    return {
        "ativos": [detalhar(a) for a in ativos],
        "totais": {
            "aplicado": dinheiro(aplicado),
            "atual": dinheiro(atual),
            "resultado": dinheiro(atual - aplicado),
            "rentabilidade": rentabilidade(aplicado, atual),
        },
        "distribuicao": distribuicao,
    }
