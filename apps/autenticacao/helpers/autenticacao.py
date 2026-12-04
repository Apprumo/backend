from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed

from apps.autenticacao.helpers.tokens import sessao_vigente

MENSAGEM_SESSAO_ENCERRADA = "Sessão encerrada. Entre novamente."


class AutenticacaoJWT(JWTAuthentication):
    """JWT que recusa tokens emitidos antes do último encerramento de sessões do usuário."""

    def get_user(self, validated_token):
        usuario = super().get_user(validated_token)
        if not sessao_vigente(validated_token, usuario):
            raise AuthenticationFailed(MENSAGEM_SESSAO_ENCERRADA, code="sessao_encerrada")
        return usuario
