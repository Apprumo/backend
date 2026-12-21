"""Ponto único para criar notificações (gatilhos reais nas fatias de amigos)."""

from apps.notificacoes.models import Notificacao


def notificar(usuario, tipo, mensagem, rota=""):
    """`usuario=None` acontece com convite para e-mail sem conta: não notifica ninguém."""
    if usuario is None:
        return None
    return Notificacao.objects.create(
        usuario=usuario, tipo=tipo, mensagem=mensagem, rota=rota
    )
