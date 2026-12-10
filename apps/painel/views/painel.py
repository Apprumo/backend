import logging

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.comum.helpers.resposta import resposta_erro, resposta_ok
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import generics, serializers, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated

from apps.comum.helpers.para_json import para_json
from apps.financeiro.helpers.mes import mes_da_requisicao
from apps.painel.services.painel import montar_painel

logger = logging.getLogger(__name__)


class PainelViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """J21 — números de todos os quadros do início, já calculados."""

    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    serializer_class = serializers.Serializer

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "mes",
                str,
                description="Mês no formato AAAA-MM. Sem ele, o mês atual.",
            ),
        ],
        responses={
            200: inline_serializer(
                "Painel",
                {
                    "mensagem": serializers.CharField(),
                    "mes": serializers.CharField(),
                    "resumo": serializers.DictField(),
                    "categorias": serializers.ListField(),
                    "proximas": serializers.ListField(),
                    "seis_meses": serializers.ListField(),
                    "objetivos": serializers.ListField(),
                    "carteira": serializers.DictField(),
                    "faturas": serializers.ListField(),
                    "amigos": serializers.DictField(),
                },
            ),
            400: MensagemErroSerializer,
        },
    )
    def list(self, request):
        mes = mes_da_requisicao(request)
        if mes is None:
            return resposta_erro(
                "Mês inválido. Use AAAA-MM.",
                status.HTTP_400_BAD_REQUEST,
            )
        dados = para_json(montar_painel(request.user, mes))
        logger.info("Painel calculado. usuario=%s", request.user.pk)
        return resposta_ok("Painel obtido com sucesso.", dados)
