"""Convites e amizade (§7.1). O convite nunca revela se o e-mail tem conta."""

from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.amigos.enums.tipos import SituacaoAmizade, SituacaoParticipacao
from apps.amigos.helpers.amizades import do_usuario
from apps.amigos.models import Amizade, Participacao

ABERTAS = (SituacaoAmizade.PENDENTE, SituacaoAmizade.ACEITA)


def convidar(usuario, email, por=None):
    """Cria o convite se fizer sentido; a resposta para a tela é sempre a mesma."""
    email = email.strip().lower()
    convidado = get_user_model().objects.filter(email__iexact=email).first()
    abertas = Amizade.objects.filter(situacao__in=ABERTAS)
    if abertas.filter(solicitante=usuario, email_convidado__iexact=email).exists():
        return None
    if (
        convidado is not None
        and abertas.filter(do_usuario(usuario)).filter(do_usuario(convidado)).exists()
    ):
        return None
    return Amizade.objects.create(
        solicitante=usuario,
        convidado=convidado,
        email_convidado=email,
        criado_por=por,
    )


def responder(amizade, usuario, aceitar):
    amizade.convidado = usuario
    amizade.situacao = SituacaoAmizade.ACEITA if aceitar else SituacaoAmizade.RECUSADA
    amizade.respondido_em = timezone.now()
    amizade.atualizado_por = usuario
    amizade.save()


def cancelar(amizade, usuario):
    amizade.situacao = SituacaoAmizade.CANCELADA
    amizade.atualizado_por = usuario
    amizade.save()


def remover(amizade, usuario):
    """O que aguardava volta inteiro para quem lançou; o resto fica (§7.1)."""
    amizade.situacao = SituacaoAmizade.REMOVIDA
    amizade.atualizado_por = usuario
    amizade.save()
    Participacao.objects.filter(
        amizade=amizade, situacao=SituacaoParticipacao.AGUARDANDO
    ).update(situacao=SituacaoParticipacao.CANCELADA, atualizado_em=timezone.now())
