import logging

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.comum.helpers.resposta import resposta_erro, resposta_ok
from apps.financeiro.helpers.mes import mes_da_requisicao
from apps.financeiro.serializers.resumo_mes import ResumoMesSerializer
from apps.financeiro.services.resumo_mes import calcular_resumo

logger = logging.getLogger(__name__)


class ResumoMesViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """Totais e saldos do mês (J10). Somente leitura; o cliente não recalcula."""

    serializer_class = ResumoMesSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "mes",
                str,
                description="Mês no formato AAAA-MM. Sem ele, o mês atual.",
            ),
        ],
        responses={200: ResumoMesSerializer, 400: MensagemErroSerializer},
    )
    def list(self, request):
        mes = mes_da_requisicao(request)
        if mes is None:
            return resposta_erro(
                "Mês inválido. Use AAAA-MM.",
                status.HTTP_400_BAD_REQUEST,
            )
        resumo = calcular_resumo(request.user, mes)
        logger.info("Resumo do mês calculado. usuario=%s", request.user.pk)
        return resposta_ok(
            "Resumo do mês obtido com sucesso.",
            dict(self.get_serializer(resumo).data),
        )
