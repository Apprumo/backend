"""Te deve, você deve, aguardando e acertos (§7.5).

"Te deve" de um amigo = partes reconhecidas dele, nos meses que já chegaram, menos o
que ele já acertou. O acerto abate da despesa mais antiga para a mais nova e não é
renda nem despesa.
"""

from decimal import Decimal

from django.utils import timezone

from apps.amigos.enums.tipos import SituacaoParticipacao
from apps.amigos.helpers.amizades import outro_lado
from apps.amigos.models import Acerto, Participacao
from apps.amigos.services.meses import meses_da_despesa, parte_no_mes
from apps.financeiro.helpers.mes import primeiro_dia

ZERO = Decimal("0.00")


class ErroAcerto(Exception):
    pass


def _reais(valor):
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def _da_despesa_de(credor, devedor):
    return (
        Participacao.objects.filter(
            compartilhamento__despesa__usuario=credor,
            participante=devedor,
            compartilhamento__excluido=False,
            compartilhamento__despesa__excluido=False,
        )
        .select_related("compartilhamento__despesa__cartao")
        .order_by("compartilhamento__despesa__data", "criado_em")
    )


def parte_ate(participacao, hoje):
    """Quanto da parte já venceu (meses até o atual)."""
    despesa = participacao.compartilhamento.despesa
    return sum(
        (
            parte_no_mes(participacao.valor_parte, valor, despesa.valor)
            for _, valor, _ in meses_da_despesa(despesa, primeiro_dia(hoje))
        ),
        ZERO,
    )


def devido(participacao, hoje=None):
    hoje = hoje or timezone.localdate()
    return max(parte_ate(participacao, hoje) - participacao.valor_acertado, ZERO)


def saldo_entre(usuario, amigo, hoje=None):
    """Do ponto de vista de `usuario`: te deve, você deve e aguardando."""
    hoje = hoje or timezone.localdate()
    te_deve = ZERO
    aguardando = ZERO
    for p in _da_despesa_de(usuario, amigo):
        if p.situacao == SituacaoParticipacao.RECONHECIDA:
            te_deve += devido(p, hoje)
        elif p.situacao == SituacaoParticipacao.AGUARDANDO:
            aguardando += p.valor_parte
    voce_deve = ZERO
    for p in _da_despesa_de(amigo, usuario):
        if p.situacao == SituacaoParticipacao.RECONHECIDA:
            voce_deve += devido(p, hoje)
    return {"te_deve": te_deve, "voce_deve": voce_deve, "aguardando": aguardando}


def acertar(amizade, credor, valor, data, por=None, hoje=None):
    """Quem recebeu registra. Recusa acima do devido (§7.5)."""
    devedor = outro_lado(amizade, credor)
    reconhecidas = [
        p
        for p in _da_despesa_de(credor, devedor)
        if p.situacao == SituacaoParticipacao.RECONHECIDA
    ]
    abertos = [(p, devido(p, hoje)) for p in reconhecidas]
    total = sum((d for _, d in abertos), ZERO)
    if valor > total:
        raise ErroAcerto(f"O valor passa do que o amigo deve ({_reais(total)}).")
    restante = valor
    for participacao, aberto in abertos:
        if restante <= ZERO:
            break
        abate = min(aberto, restante)
        if abate > ZERO:
            participacao.valor_acertado += abate
            participacao.atualizado_por = por
            participacao.save()
            restante -= abate
    return Acerto.objects.create(
        amizade=amizade,
        credor=credor,
        devedor=devedor,
        valor=valor,
        data=data,
        criado_por=por,
    )
