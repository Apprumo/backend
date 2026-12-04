import logging

from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.helpers.painel import padrao
from apps.autenticacao.helpers.preferencias import painel_para_exibir, painel_salvo
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.autenticacao.serializers.preferencia_painel import (
    PreferenciaPainelSerializer,
)
from apps.comum.helpers.resposta import resposta_erro, resposta_ok

logger = logging.getLogger(__name__)


class PreferenciaPainelViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """Painel inicial e gráfico da carteira do usuário autenticado (J21)."""

    serializer_class = PreferenciaPainelSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)

    @extend_schema(
        responses={200: PreferenciaPainelSerializer, 401: MensagemErroSerializer},
    )
    def retrieve(self, request):
        preferencia = painel_para_exibir(request.user)
        return resposta_ok(
            "Painel obtido com sucesso.",
            dict(self.get_serializer(preferencia).data),
        )

    @extend_schema(
        request=PreferenciaPainelSerializer,
        responses={
            200: PreferenciaPainelSerializer,
            400: MensagemErroSerializer,
            401: MensagemErroSerializer,
        },
    )
    def partial_update(self, request):
        salvo = painel_salvo(request.user)
        serializer = self.get_serializer(salvo, data=request.data, partial=True)
        if not serializer.is_valid():
            logger.warning("Painel recusado. campos=%s", list(serializer.errors))
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        if salvo is None:
            # O que não veio no primeiro PATCH começa no padrão.
            faltando = {
                chave: valor
                for chave, valor in padrao().items()
                if chave not in serializer.validated_data
            }
            serializer.save(usuario=request.user, criado_por=request.user, **faltando)
        else:
            serializer.save(atualizado_por=request.user)
        logger.info("Painel salvo. usuario=%s", request.user.pk)
        return resposta_ok("Painel salvo.", dict(serializer.data))
