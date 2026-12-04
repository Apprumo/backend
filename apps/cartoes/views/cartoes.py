import logging

from django.db import transaction
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, serializers, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.cartoes.helpers.cartoes import buscar_cartao
from apps.cartoes.helpers.pagamentos import buscar_pagamento_fatura
from apps.cartoes.models import Cartao, PagamentoFatura
from apps.cartoes.serializers.cartoes import CartaoSerializer
from apps.cartoes.serializers.fatura import FaturaSerializer, ResumoCartaoSerializer
from apps.cartoes.services.fatura import montar_fatura, resumo_do_cartao
from apps.comum.helpers.resposta import resposta_erro, resposta_ok
from apps.financeiro.helpers.mes import ler_mes
from apps.financeiro.helpers.rotas import UUID_REGEX
from apps.financeiro.serializers.mensagem import MensagemFinanceiroSerializer

logger = logging.getLogger(__name__)

MENSAGEM_NAO_ENCONTRADO = "Cartão não encontrado."
MENSAGEM_MES_INVALIDO = "Mês inválido. Use AAAA-MM."
MES_NA_URL = r"faturas/(?P<mes>[0-9]{4}-[0-9]{2})"


class CartaoViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = CartaoSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    lookup_value_regex = UUID_REGEX

    def _com_resumo(self, cartao):
        dados = dict(self.get_serializer(cartao).data)
        dados.update(ResumoCartaoSerializer(resumo_do_cartao(cartao)).data)
        return dados

    @extend_schema(
        responses={
            200: inline_serializer(
                "ListaCartoes",
                {
                    "mensagem": serializers.CharField(),
                    "cartoes": CartaoSerializer(many=True),
                },
            ),
        },
    )
    def list(self, request):
        cartoes = Cartao.objects.filter(usuario=request.user)
        dados = [self._com_resumo(cartao) for cartao in cartoes]
        logger.info("Cartões listados. usuario=%s", request.user.pk)
        return resposta_ok("Cartões obtidos com sucesso.", {"cartoes": dados})

    @extend_schema(
        request=CartaoSerializer,
        responses={201: CartaoSerializer, 400: MensagemErroSerializer},
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Cartão recusado. campos=%s", list(serializer.errors))
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        cartao = serializer.save(usuario=request.user, criado_por=request.user)
        logger.info("Cartão criado. id=%s", cartao.pk)
        return resposta_ok(
            "Cartão cadastrado.",
            self._com_resumo(cartao),
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(responses={200: CartaoSerializer, 404: MensagemErroSerializer})
    def retrieve(self, request, pk=None):
        cartao = buscar_cartao(request.user, pk)
        if cartao is None:
            logger.warning("Cartão não encontrado. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        return resposta_ok("Cartão obtido com sucesso.", self._com_resumo(cartao))

    @extend_schema(
        request=CartaoSerializer,
        responses={
            200: CartaoSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    def partial_update(self, request, pk=None):
        cartao = buscar_cartao(request.user, pk)
        if cartao is None:
            logger.warning("Cartão não encontrado. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(cartao, data=request.data, partial=True)
        if not serializer.is_valid():
            logger.warning(
                "Edição de cartão recusada. campos=%s", list(serializer.errors)
            )
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        serializer.save(atualizado_por=request.user)
        logger.info("Cartão editado. id=%s", cartao.pk)
        return resposta_ok("Cartão atualizado.", self._com_resumo(cartao))

    @extend_schema(
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer},
    )
    def destroy(self, request, pk=None):
        cartao = buscar_cartao(request.user, pk)
        if cartao is None:
            logger.warning("Cartão não encontrado. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        cartao.excluir_logicamente(por=request.user)
        logger.info("Cartão excluído logicamente. id=%s", cartao.pk)
        return resposta_ok(
            "Cartão excluído. As compras já lançadas continuam no histórico."
        )

    @extend_schema(responses={200: FaturaSerializer, 404: MensagemErroSerializer})
    @action(detail=True, methods=["get"], url_path=MES_NA_URL)
    def fatura(self, request, pk=None, mes=None):
        cartao = buscar_cartao(request.user, pk)
        if cartao is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        mes_fatura = ler_mes(mes)
        if mes_fatura is None:
            return resposta_erro(MENSAGEM_MES_INVALIDO, status.HTTP_400_BAD_REQUEST)
        dados = FaturaSerializer(montar_fatura(cartao, mes_fatura)).data
        logger.info("Fatura obtida. cartao=%s", cartao.pk)
        return resposta_ok("Fatura obtida com sucesso.", dict(dados))

    @extend_schema(
        request=None,
        responses={
            200: FaturaSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path=MES_NA_URL + "/pagar")
    def pagar_fatura(self, request, pk=None, mes=None):
        cartao = buscar_cartao(request.user, pk)
        if cartao is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        mes_fatura = ler_mes(mes)
        if mes_fatura is None:
            return resposta_erro(MENSAGEM_MES_INVALIDO, status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            if buscar_pagamento_fatura(cartao, mes_fatura) is None:
                PagamentoFatura.objects.create(
                    cartao=cartao,
                    mes_referencia=mes_fatura,
                    criado_por=request.user,
                )
        logger.info("Fatura marcada como paga. cartao=%s", cartao.pk)
        dados = FaturaSerializer(montar_fatura(cartao, mes_fatura)).data
        return resposta_ok("Fatura marcada como paga.", dict(dados))

    @extend_schema(
        request=None,
        responses={
            200: FaturaSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(
        detail=True,
        methods=["post"],
        url_path=MES_NA_URL + "/desfazer-pagamento",
    )
    def desfazer_pagamento_fatura(self, request, pk=None, mes=None):
        cartao = buscar_cartao(request.user, pk)
        if cartao is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        mes_fatura = ler_mes(mes)
        if mes_fatura is None:
            return resposta_erro(MENSAGEM_MES_INVALIDO, status.HTTP_400_BAD_REQUEST)
        pagamento = buscar_pagamento_fatura(cartao, mes_fatura)
        if pagamento is not None:
            pagamento.excluir_logicamente(por=request.user)
        logger.info("Marca de paga da fatura removida. cartao=%s", cartao.pk)
        dados = FaturaSerializer(montar_fatura(cartao, mes_fatura)).data
        return resposta_ok("Marca de paga removida.", dict(dados))
