import logging

from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication

from apps.autenticacao.helpers.tokens import invalidar_tokens
from apps.autenticacao.models import Usuario
from apps.autenticacao.serializers.confirmacao_recuperacao import (
    ConfirmacaoRecuperacaoSerializer,
)
from apps.autenticacao.serializers.recuperacao import RecuperacaoSerializer
from apps.autenticacao.services.recuperacao import (
    decodificar_token,
    enviar_email_recuperacao,
    montar_token,
)

logger = logging.getLogger(__name__)


class RecuperacaoViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = RecuperacaoSerializer
    permission_classes = [AllowAny]
    authentication_classes = (JWTAuthentication, SessionAuthentication)

    @extend_schema(
        request=RecuperacaoSerializer,
        responses={204: None, 400: None},
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Recuperação inválida. errors=%s", serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data["email"]
        usuario = Usuario.objects.filter(email__iexact=email).first()
        if usuario is not None:
            token = montar_token(usuario)
            enviar_email_recuperacao(usuario, token)
            logger.info("Recuperação solicitada. id=%s", usuario.pk)
        else:
            logger.info("Recuperação solicitada para e-mail inexistente.")
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(
        request=ConfirmacaoRecuperacaoSerializer,
        responses={204: None, 400: None},
    )
    @action(detail=False, methods=["post"], url_path="confirmar")
    def confirmar(self, request):
        serializer = ConfirmacaoRecuperacaoSerializer(data=request.data)
        if not serializer.is_valid():
            logger.warning(
                "Confirmação de recuperação inválida. errors=%s",
                serializer.errors,
            )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        usuario, _ = decodificar_token(serializer.validated_data["token"])
        if usuario is None:
            logger.warning("Token de recuperação inválido ou expirado.")
            return Response(
                {"detail": "Token inválido ou expirado."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            usuario.set_password(serializer.validated_data["nova_senha"])
            usuario.save(update_fields=["password"])
            invalidar_tokens(usuario)
        logger.info("Senha redefinida. id=%s", usuario.pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
