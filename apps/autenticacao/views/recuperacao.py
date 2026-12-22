import logging

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as ErroValidacaoDjango
from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny

from apps.autenticacao.helpers.limite import (
    LimiteConfirmacaoRecuperacao,
    LimitePedidoRecuperacao,
)
from apps.autenticacao.helpers.tokens import invalidar_tokens
from apps.autenticacao.models import Usuario
from apps.autenticacao.serializers.confirmacao_recuperacao import (
    ConfirmacaoRecuperacaoSerializer,
)
from apps.autenticacao.serializers.mensagem import MensagemSerializer
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.autenticacao.serializers.recuperacao import RecuperacaoSerializer
from apps.autenticacao.services.recuperacao import (
    decodificar_token,
    enviar_email_recuperacao,
    enviar_email_senha_alterada,
    montar_token,
)
from apps.comum.helpers.resposta import resposta_erro, resposta_ok

logger = logging.getLogger(__name__)


class RecuperacaoViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = RecuperacaoSerializer
    permission_classes = [AllowAny]
    authentication_classes = ()

    def get_throttles(self):
        if getattr(self, "action", None) == "confirmar":
            return [LimiteConfirmacaoRecuperacao()]
        return [LimitePedidoRecuperacao()]

    MENSAGEM_PEDIDO = (
        "Se este e-mail tiver uma conta no Apprumo, enviamos um link para "
        "redefinição de senha."
    )

    @extend_schema(
        request=RecuperacaoSerializer,
        responses={
            200: MensagemSerializer,
            400: MensagemErroSerializer,
            429: MensagemErroSerializer,
            503: MensagemErroSerializer,
        },
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Recuperação inválida. errors=%s", serializer.errors)
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )

        email = serializer.validated_data["email"]
        usuario = Usuario.objects.filter(email__iexact=email).first()
        if usuario is None:
            # Mesma resposta de quando a conta existe: não dá para alguém descobrir,
            # por aqui, se um e-mail tem conta no Apprumo (evita enumeração de contas).
            logger.info("Recuperação solicitada para e-mail inexistente.")
            return resposta_ok(self.MENSAGEM_PEDIDO)

        usuario.last_login = timezone.now()
        usuario.save(update_fields=["last_login"])
        token = montar_token(usuario)
        backend = settings.MAILERS["default"]["BACKEND"]
        try:
            enviar_email_recuperacao(usuario, token)
        except Exception:
            logger.exception(
                "Falha ao enviar e-mail de recuperação. id=%s backend=%s",
                usuario.pk,
                backend,
            )
            return resposta_erro(
                "Não foi possível enviar o e-mail. Tente de novo.",
                status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        logger.info(
            "E-mail de recuperação enviado. id=%s backend=%s",
            usuario.pk,
            backend,
        )
        return resposta_ok(self.MENSAGEM_PEDIDO)

    @extend_schema(
        request=ConfirmacaoRecuperacaoSerializer,
        responses={
            200: MensagemSerializer,
            400: MensagemErroSerializer,
            429: MensagemErroSerializer,
        },
    )
    @action(detail=False, methods=["post"], url_path="confirmar")
    def confirmar(self, request):
        serializer = ConfirmacaoRecuperacaoSerializer(data=request.data)
        if not serializer.is_valid():
            logger.warning(
                "Confirmação de recuperação inválida. errors=%s",
                serializer.errors,
            )
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )

        usuario, _ = decodificar_token(serializer.validated_data["token"])
        if usuario is None:
            logger.warning("Token de recuperação inválido ou expirado.")
            return resposta_erro(
                "Token inválido ou expirado.",
                status.HTTP_400_BAD_REQUEST,
            )

        nova_senha = serializer.validated_data["nova_senha"]
        try:
            validate_password(nova_senha, user=usuario)
        except ErroValidacaoDjango as erro:
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                {"nova_senha": list(erro.messages)},
            )

        with transaction.atomic():
            usuario.set_password(nova_senha)
            usuario.save(update_fields=["password"])
            invalidar_tokens(usuario)
        logger.info("Senha redefinida e sessões encerradas. id=%s", usuario.pk)
        try:
            enviar_email_senha_alterada(usuario)
        except Exception:
            # A senha já foi trocada e as sessões encerradas; o aviso não pode desfazer isso.
            logger.exception("Falha ao avisar troca de senha por e-mail. id=%s", usuario.pk)
        return resposta_ok("Senha redefinida com sucesso.")
