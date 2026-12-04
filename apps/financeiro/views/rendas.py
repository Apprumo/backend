import logging

from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import generics, serializers, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.comum.helpers.resposta import resposta_erro, resposta_ok
from apps.financeiro.enums.tipo_renda import TipoRenda
from apps.financeiro.helpers.mes import formatar_mes, mes_atual, mes_da_requisicao
from apps.financeiro.helpers.rendas import buscar_renda
from apps.financeiro.helpers.rotas import UUID_REGEX
from apps.financeiro.serializers.mensagem import MensagemFinanceiroSerializer
from apps.financeiro.serializers.mes import MesSerializer
from apps.financeiro.serializers.rendas import RendaSerializer
from apps.financeiro.services.rendas_do_mes import rendas_do_mes

logger = logging.getLogger(__name__)

MENSAGEM_NAO_ENCONTRADA = "Renda não encontrada."


class RendaViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = RendaSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    lookup_value_regex = UUID_REGEX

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
                "ListaRendasDoMes",
                {
                    "mensagem": serializers.CharField(),
                    "mes": serializers.CharField(),
                    "rendas": RendaSerializer(many=True),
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
        rendas = rendas_do_mes(request.user, mes)
        logger.info("Rendas do mês listadas. usuario=%s", request.user.pk)
        return resposta_ok(
            "Rendas obtidas com sucesso.",
            {
                "mes": formatar_mes(mes),
                "rendas": self.get_serializer(rendas, many=True).data,
            },
        )

    @extend_schema(
        request=RendaSerializer,
        responses={201: RendaSerializer, 400: MensagemErroSerializer},
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Renda recusada. campos=%s", list(serializer.errors))
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        renda = serializer.save(usuario=request.user, criado_por=request.user)
        logger.info("Renda criada. id=%s", renda.pk)
        return resposta_ok(
            "Renda registrada.",
            dict(serializer.data),
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(responses={200: RendaSerializer, 404: MensagemErroSerializer})
    def retrieve(self, request, pk=None):
        renda = buscar_renda(request.user, pk)
        if renda is None:
            logger.warning("Renda não encontrada. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        return resposta_ok(
            "Renda obtida com sucesso.",
            dict(self.get_serializer(renda).data),
        )

    @extend_schema(
        request=RendaSerializer,
        responses={
            200: RendaSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    def partial_update(self, request, pk=None):
        renda = buscar_renda(request.user, pk)
        if renda is None:
            logger.warning("Renda não encontrada. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(renda, data=request.data, partial=True)
        if not serializer.is_valid():
            logger.warning(
                "Edição de renda recusada. campos=%s", list(serializer.errors)
            )
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        extras = {"atualizado_por": request.user}
        if serializer.validated_data.get("tipo") == TipoRenda.EXTRA:
            extras["encerrada_em"] = None
        serializer.save(**extras)
        logger.info("Renda editada. id=%s", renda.pk)
        return resposta_ok("Renda atualizada.", dict(serializer.data))

    @extend_schema(
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer},
    )
    def destroy(self, request, pk=None):
        renda = buscar_renda(request.user, pk)
        if renda is None:
            logger.warning("Renda não encontrada. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        renda.excluir_logicamente(por=request.user)
        logger.info("Renda excluída logicamente. id=%s", renda.pk)
        return resposta_ok("Renda excluída.")

    @extend_schema(
        request=MesSerializer,
        responses={
            200: RendaSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path="encerrar")
    def encerrar(self, request, pk=None):
        renda = buscar_renda(request.user, pk)
        if renda is None:
            logger.warning("Renda não encontrada. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        if renda.tipo != TipoRenda.FIXA:
            return resposta_erro(
                "Só renda fixa pode ser encerrada.",
                status.HTTP_400_BAD_REQUEST,
            )
        corpo = MesSerializer(data=request.data)
        if not corpo.is_valid():
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                corpo.errors,
            )
        mes = corpo.validated_data.get("mes") or mes_atual()
        if mes < renda.mes_referencia:
            return resposta_erro(
                "O último mês não pode ser antes do primeiro.",
                status.HTTP_400_BAD_REQUEST,
            )
        renda.encerrada_em = mes
        renda.atualizado_por = request.user
        renda.save(update_fields=["encerrada_em", "atualizado_por"])
        logger.info("Renda fixa encerrada. id=%s", renda.pk)
        return resposta_ok(
            "Renda fixa encerrada.",
            dict(self.get_serializer(renda).data),
        )
