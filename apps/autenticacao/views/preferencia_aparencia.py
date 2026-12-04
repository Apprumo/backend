import logging

from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.helpers.preferencias import aparencia_do_usuario
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.autenticacao.serializers.preferencia_aparencia import (
    PreferenciaAparenciaSerializer,
)
from apps.comum.helpers.resposta import resposta_erro, resposta_ok

logger = logging.getLogger(__name__)


class PreferenciaAparenciaViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """Aparência do usuário autenticado (J22): uma por usuário, vale em todo lugar."""

    serializer_class = PreferenciaAparenciaSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)

    @extend_schema(
        responses={200: PreferenciaAparenciaSerializer, 401: MensagemErroSerializer},
    )
    def retrieve(self, request):
        preferencia = aparencia_do_usuario(request.user)
        return resposta_ok(
            "Aparência obtida com sucesso.",
            dict(self.get_serializer(preferencia).data),
        )

    @extend_schema(
        request=PreferenciaAparenciaSerializer,
        responses={
            200: PreferenciaAparenciaSerializer,
            400: MensagemErroSerializer,
            401: MensagemErroSerializer,
        },
    )
    def partial_update(self, request):
        preferencia = aparencia_do_usuario(request.user)
        nova = preferencia._state.adding
        serializer = self.get_serializer(
            None if nova else preferencia,
            data=request.data,
            partial=True,
        )
        if not serializer.is_valid():
            logger.warning("Aparência recusada. campos=%s", list(serializer.errors))
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        if nova:
            serializer.save(usuario=request.user, criado_por=request.user)
        else:
            serializer.save(atualizado_por=request.user)
        logger.info("Aparência salva. usuario=%s", request.user.pk)
        return resposta_ok("Aparência salva.", dict(serializer.data))
