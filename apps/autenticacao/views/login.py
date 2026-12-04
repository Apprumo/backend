import logging

from django.contrib.auth.hashers import check_password
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.permissions import AllowAny

from apps.autenticacao.helpers.limite import LimiteLoginPorEmail, LimiteLoginPorIp
from apps.autenticacao.helpers.tokens import tokens_para
from apps.autenticacao.models import Usuario
from apps.autenticacao.serializers.login import LoginSerializer
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.autenticacao.serializers.tokens import TokensSerializer
from apps.comum.helpers.resposta import resposta_erro, resposta_ok

logger = logging.getLogger(__name__)


class LoginViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]
    # Login não autentica ninguém pelo header: evita pular limite com token de outra conta.
    authentication_classes = ()
    throttle_classes = [LimiteLoginPorIp, LimiteLoginPorEmail]

    @extend_schema(
        request=LoginSerializer,
        responses={
            200: TokensSerializer,
            400: MensagemErroSerializer,
            401: MensagemErroSerializer,
        },
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Login inválido. errors=%s", serializer.errors)
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )

        email = serializer.validated_data["email"]
        senha = serializer.validated_data["senha"]
        usuario = Usuario.objects.filter(email__iexact=email).first()
        if usuario is None or not check_password(senha, usuario.password):
            logger.warning("Login recusado.")
            return resposta_erro(
                "E-mail ou senha inválidos.",
                status.HTTP_401_UNAUTHORIZED,
            )

        logger.info("Login concluído. id=%s", usuario.pk)
        usuario.last_login = timezone.now()
        usuario.save(update_fields=["last_login"])
        return resposta_ok("Login realizado com sucesso.", tokens_para(usuario))
