import logging

from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.autenticacao.helpers.autenticacao import (
    MENSAGEM_SESSAO_ENCERRADA,
    AutenticacaoJWT,
)
from apps.autenticacao.helpers.tokens import sessao_vigente, tokens_para
from apps.autenticacao.models import Usuario
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.autenticacao.serializers.refresh import RefreshSerializer
from apps.autenticacao.serializers.tokens import TokensSerializer
from apps.comum.helpers.resposta import resposta_erro, resposta_ok

logger = logging.getLogger(__name__)


class RefreshViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = RefreshSerializer
    permission_classes = [AllowAny]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)

    @extend_schema(
        request=RefreshSerializer,
        responses={
            200: TokensSerializer,
            400: MensagemErroSerializer,
            401: MensagemErroSerializer,
        },
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Refresh inválido. errors=%s", serializer.errors)
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )

        try:
            antigo = RefreshToken(serializer.validated_data["refresh"])
            usuario_id = antigo.payload.get("user_id")
            antigo.blacklist()
            usuario = Usuario.objects.filter(pk=usuario_id).first()
            if usuario is None:
                logger.warning("Refresh sem usuário ativo. user_id=%s", usuario_id)
                return resposta_erro(
                    "Refresh inválido.",
                    status.HTTP_401_UNAUTHORIZED,
                )
            if not sessao_vigente(antigo, usuario):
                logger.warning("Refresh de sessão encerrada. id=%s", usuario.pk)
                return resposta_erro(
                    MENSAGEM_SESSAO_ENCERRADA,
                    status.HTTP_401_UNAUTHORIZED,
                )
            tokens = tokens_para(usuario, sessao=antigo.get("sessao"))
            logger.info("Refresh concluído. id=%s", usuario.pk)
            return resposta_ok("Token renovado com sucesso.", tokens)
        except TokenError:
            logger.warning("Refresh expirado ou recusado.")
            return resposta_erro(
                "Refresh inválido ou expirado.",
                status.HTTP_401_UNAUTHORIZED,
            )
