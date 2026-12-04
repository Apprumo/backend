import logging

from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.helpers.tokens import encerrar_sessao
from apps.autenticacao.models import Usuario
from apps.autenticacao.serializers.mensagem import MensagemSerializer
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.autenticacao.serializers.sair import SairSerializer
from apps.comum.helpers.resposta import resposta_erro, resposta_ok

logger = logging.getLogger(__name__)


class SairViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = SairSerializer
    permission_classes = [AllowAny]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)

    @extend_schema(
        request=SairSerializer,
        responses={
            200: MensagemSerializer,
            400: MensagemErroSerializer,
            401: MensagemErroSerializer,
        },
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Saída inválida. errors=%s", serializer.errors)
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )

        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            token.blacklist()
            usuario = Usuario.todos.filter(pk=token.get("user_id")).first()
            if usuario is not None:
                # Recusa também o access deste dispositivo, que ainda valeria até 5 min.
                encerrar_sessao(token, usuario)
        except TokenError:
            logger.warning("Saída com refresh inválido.")
            return resposta_erro(
                "Refresh inválido ou expirado.",
                status.HTTP_401_UNAUTHORIZED,
            )

        logger.info("Saída concluída.")
        return resposta_ok("Sessão encerrada com sucesso.")
