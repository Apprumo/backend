import uuid

from django.db.models import F
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import RefreshToken

CLAIM_VERSAO_SESSAO = "versao_sessao"
CLAIM_SESSAO = "sessao"


def tokens_para(usuario, sessao=None):
    """Emite access + refresh. `sessao` identifica o dispositivo e passa de um refresh para o outro."""
    refresh = RefreshToken.for_user(usuario)
    # O access herda as claims do refresh, então os dois levam versão e sessão.
    refresh[CLAIM_VERSAO_SESSAO] = usuario.versao_sessao
    refresh[CLAIM_SESSAO] = str(sessao or uuid.uuid4())
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


def sessao_vigente(token, usuario):
    """Token sem versão/sessão (emitido antes destas regras), de versão antiga ou de sessão encerrada não vale."""
    from apps.autenticacao.models import SessaoEncerrada

    if token.get(CLAIM_VERSAO_SESSAO) != usuario.versao_sessao:
        return False
    sessao = token.get(CLAIM_SESSAO)
    if not sessao:
        return False
    return not SessaoEncerrada.todos.filter(sessao=sessao).exists()


def encerrar_sessao(token, usuario):
    """Encerra só a sessão deste dispositivo (Sair)."""
    from apps.autenticacao.models import SessaoEncerrada

    sessao = token.get(CLAIM_SESSAO)
    if sessao:
        SessaoEncerrada.todos.get_or_create(sessao=sessao, defaults={"usuario": usuario})


def invalidar_tokens(usuario):
    """Encerra todas as sessões do usuário na hora: refresh na blacklist e access recusado."""
    type(usuario).todos.filter(pk=usuario.pk).update(
        versao_sessao=F("versao_sessao") + 1
    )
    usuario.refresh_from_db(fields=["versao_sessao"])
    for pendente in OutstandingToken.objects.filter(user=usuario):
        BlacklistedToken.objects.get_or_create(token=pendente)
