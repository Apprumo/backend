"""Cadastro, aporte, resgate, atualização de valor e encerramento (§12.3, §12.6).

Cada operação grava a movimentação e ajusta a posição do ativo. Aporte marcado
para tirar do saldo não pode passar do saldo atual do mês da `data`.
"""

from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from apps.financeiro.helpers.mes import primeiro_dia
from apps.financeiro.services.resumo_mes import calcular_resumo
from apps.investimentos.enums.tipos import StatusAtivo
from apps.investimentos.enums.tipos import TipoMovimentacaoInvestimento as Tipo
from apps.investimentos.models import Investimento, MovimentacaoInvestimento

ZERO = Decimal("0.00")


class ErroInvestimento(Exception):
    """Regra de negócio recusada. `campo` diz onde mostrar a mensagem."""

    def __init__(self, mensagem, campo="valor"):
        super().__init__(mensagem)
        self.campo = campo


def _reais(valor):
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def _conferir_saldo(usuario, valor, data, campo="valor"):
    disponivel = calcular_resumo(usuario, primeiro_dia(data))["saldo_atual"]
    if valor > disponivel:
        raise ErroInvestimento(
            "O valor passa do saldo disponível do mês "
            f"({_reais(max(disponivel, ZERO))}). Desmarque \"Tirar do saldo do mês\" "
            "se o dinheiro não saiu da sua conta.",
            campo,
        )


def _conferir_ativo(ativo):
    if ativo.status == StatusAtivo.ENCERRADO:
        raise ErroInvestimento("Este ativo está encerrado.", "status")


def _registrar(ativo, tipo, valor, data, por, tira_do_saldo=False):
    return MovimentacaoInvestimento.objects.create(
        investimento=ativo,
        tipo=tipo,
        valor=valor,
        data=data,
        tira_do_saldo=tira_do_saldo,
        criado_por=por,
    )


def cadastrar(usuario, dados, tira_do_saldo, por=None):
    """Cria o ativo e o aporte inicial (e a marcação, se o atual for outro)."""
    data = dados.get("data_aplicacao_inicial") or timezone.localdate()
    aplicado = dados["valor_aplicado"]
    if tira_do_saldo:
        _conferir_saldo(usuario, aplicado, data, "valor_aplicado")
    ativo = Investimento.objects.create(usuario=usuario, criado_por=por, **dados)
    _registrar(ativo, Tipo.APORTE, aplicado, data, por, tira_do_saldo)
    if dados["valor_atual"] != aplicado:
        hoje = timezone.localdate()
        _registrar(ativo, Tipo.ATUALIZACAO_VALOR, dados["valor_atual"], hoje, por)
    return ativo


def aportar(ativo, valor, data=None, tira_do_saldo=True, por=None):
    _conferir_ativo(ativo)
    data = data or timezone.localdate()
    if tira_do_saldo:
        _conferir_saldo(ativo.usuario_id, valor, data)
    _registrar(ativo, Tipo.APORTE, valor, data, por, tira_do_saldo)
    ativo.valor_aplicado += valor
    ativo.valor_atual += valor
    ativo.atualizado_por = por
    ativo.save()
    return ativo


def resgatar(ativo, valor, data=None, por=None):
    """Volta para o caixa. O aplicado cai na mesma proporção do atual resgatado."""
    _conferir_ativo(ativo)
    if valor > ativo.valor_atual:
        raise ErroInvestimento(
            f"O valor passa do valor atual do ativo ({_reais(ativo.valor_atual)})."
        )
    _registrar(ativo, Tipo.RESGATE, valor, data or timezone.localdate(), por)
    restante = ativo.valor_atual - valor
    if restante == ZERO:
        ativo.valor_aplicado = ZERO
    else:
        ativo.valor_aplicado = (
            ativo.valor_aplicado * restante / ativo.valor_atual
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    ativo.valor_atual = restante
    ativo.atualizado_por = por
    ativo.save()
    return ativo


def atualizar_valor(ativo, valor_atual, data=None, por=None):
    """Marcação a mercado: só o valor atual muda; o caixa não (§12.3)."""
    _conferir_ativo(ativo)
    _registrar(
        ativo,
        Tipo.ATUALIZACAO_VALOR,
        valor_atual,
        data or timezone.localdate(),
        por,
    )
    ativo.valor_atual = valor_atual
    ativo.atualizado_por = por
    ativo.save()
    return ativo


def encerrar_ativo(ativo, por=None):
    """Resgata o que sobrou para o caixa de hoje e encerra. O histórico fica."""
    _conferir_ativo(ativo)
    if ativo.valor_atual > ZERO:
        resgatar(ativo, ativo.valor_atual, por=por)
    ativo.status = StatusAtivo.ENCERRADO
    ativo.atualizado_por = por
    ativo.save()
    return ativo
