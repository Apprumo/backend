import logging

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, serializers, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.comum.helpers.resposta import resposta_erro, resposta_ok
from apps.financeiro.helpers.categorias import buscar_categoria, categoria_em_uso
from apps.financeiro.helpers.rotas import UUID_REGEX
from apps.financeiro.models import Categoria
from apps.financeiro.serializers.categorias import CategoriaSerializer
from apps.financeiro.serializers.mensagem import MensagemFinanceiroSerializer

logger = logging.getLogger(__name__)

MENSAGEM_NAO_ENCONTRADA = "Categoria não encontrada."


class CategoriaViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = CategoriaSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    lookup_value_regex = UUID_REGEX

    @extend_schema(
        responses={
            200: inline_serializer(
                "ListaCategorias",
                {
                    "mensagem": serializers.CharField(),
                    "categorias": CategoriaSerializer(many=True),
                },
            ),
        },
    )
    def list(self, request):
        categorias = Categoria.objects.filter(usuario=request.user)
        dados = self.get_serializer(categorias, many=True).data
        logger.info("Categorias listadas. usuario=%s", request.user.pk)
        return resposta_ok("Categorias obtidas com sucesso.", {"categorias": dados})

    @extend_schema(
        request=CategoriaSerializer,
        responses={201: CategoriaSerializer, 400: MensagemErroSerializer},
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Categoria recusada. erros=%s", serializer.errors)
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        categoria = serializer.save(usuario=request.user, criado_por=request.user)
        logger.info("Categoria criada. id=%s", categoria.pk)
        return resposta_ok(
            "Categoria criada.",
            dict(serializer.data),
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(responses={200: CategoriaSerializer, 404: MensagemErroSerializer})
    def retrieve(self, request, pk=None):
        categoria = buscar_categoria(request.user, pk)
        if categoria is None:
            logger.warning("Categoria não encontrada. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        dados = dict(self.get_serializer(categoria).data)
        return resposta_ok("Categoria obtida com sucesso.", dados)

    @extend_schema(
        request=CategoriaSerializer,
        responses={
            200: CategoriaSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    def partial_update(self, request, pk=None):
        categoria = buscar_categoria(request.user, pk)
        if categoria is None:
            logger.warning("Categoria não encontrada. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(categoria, data=request.data, partial=True)
        if not serializer.is_valid():
            logger.warning("Edição de categoria recusada. erros=%s", serializer.errors)
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        serializer.save(atualizado_por=request.user)
        logger.info("Categoria editada. id=%s", categoria.pk)
        return resposta_ok("Categoria atualizada.", dict(serializer.data))

    @extend_schema(
        responses={
            200: MensagemFinanceiroSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    def destroy(self, request, pk=None):
        categoria = buscar_categoria(request.user, pk)
        if categoria is None:
            logger.warning("Categoria não encontrada. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        if categoria_em_uso(categoria):
            logger.warning("Categoria em uso não excluída. id=%s", pk)
            return resposta_erro(
                "Esta categoria tem despesas. Troque a categoria delas antes "
                "de excluir.",
                status.HTTP_400_BAD_REQUEST,
            )
        categoria.excluir_logicamente(por=request.user)
        logger.info("Categoria excluída logicamente. id=%s", categoria.pk)
        return resposta_ok("Categoria excluída.")
