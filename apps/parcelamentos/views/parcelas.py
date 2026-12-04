import logging

from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.comum.helpers.resposta import resposta_erro, resposta_ok
from apps.financeiro.enums.forma_pagamento import FormaPagamento
from apps.financeiro.helpers.despesas import buscar_despesa
from apps.parcelamentos.serializers.parcelas import (
    ParcelasDaDespesaSerializer,
    ResultadoSimulacaoSerializer,
    SimulacaoSerializer,
)
from apps.parcelamentos.services.parcelas import (
    detalhar_parcelas,
    dividir,
    primeira_em_aberto,
    ultima_paga,
)

logger = logging.getLogger(__name__)

MENSAGEM_NAO_ENCONTRADA = "Compra parcelada não encontrada."


class ParcelaViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """J14 — parcelas de uma compra parcelada. Pagas em ordem, uma a uma (§5.3)."""

    serializer_class = ParcelasDaDespesaSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)

    def _compra(self, request, despesa_id):
        despesa = buscar_despesa(request.user, despesa_id)
        if despesa is None or despesa.forma_pagamento != FormaPagamento.PARCELADO:
            return None
        return despesa

    def _resposta(self, mensagem, despesa):
        dados = self.get_serializer(detalhar_parcelas(despesa)).data
        return resposta_ok(mensagem, dict(dados))

    @extend_schema(
        responses={200: ParcelasDaDespesaSerializer, 404: MensagemErroSerializer},
    )
    def list(self, request, despesa_id=None):
        despesa = self._compra(request, despesa_id)
        if despesa is None:
            logger.warning("Compra parcelada não encontrada. id=%s", despesa_id)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        return self._resposta("Parcelas obtidas com sucesso.", despesa)

    @extend_schema(
        request=None,
        responses={
            200: ParcelasDaDespesaSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    def pagar_proxima(self, request, despesa_id=None):
        despesa = self._compra(request, despesa_id)
        if despesa is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        with transaction.atomic():
            parcela = primeira_em_aberto(despesa)
            if parcela is None:
                return resposta_erro(
                    "Todas as parcelas já estão pagas.",
                    status.HTTP_400_BAD_REQUEST,
                )
            parcela.paga = True
            parcela.paga_em = timezone.localdate()
            parcela.atualizado_por = request.user
            parcela.save(update_fields=["paga", "paga_em", "atualizado_por"])
        logger.info("Parcela paga. despesa=%s numero=%s", despesa.pk, parcela.numero)
        return self._resposta(f"Parcela {parcela.numero} paga.", despesa)

    @extend_schema(
        request=None,
        responses={
            200: ParcelasDaDespesaSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    def desfazer_ultima(self, request, despesa_id=None):
        despesa = self._compra(request, despesa_id)
        if despesa is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        parcela = ultima_paga(despesa)
        if parcela is None:
            return resposta_erro(
                "Nenhuma parcela foi paga por aqui.",
                status.HTTP_400_BAD_REQUEST,
            )
        parcela.paga = False
        parcela.paga_em = None
        parcela.atualizado_por = request.user
        parcela.save(update_fields=["paga", "paga_em", "atualizado_por"])
        logger.info(
            "Marca de paga removida. despesa=%s numero=%s", despesa.pk, parcela.numero
        )
        return self._resposta(
            f"Parcela {parcela.numero} voltou a ficar em aberto.", despesa
        )


class SimulacaoParcelasViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """Valores das parcelas antes de salvar (o front não divide nada)."""

    serializer_class = SimulacaoSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)

    @extend_schema(
        request=SimulacaoSerializer,
        responses={200: ResultadoSimulacaoSerializer, 400: MensagemErroSerializer},
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        quantidade = serializer.validated_data["numero_parcelas"]
        parcelas = dividir(serializer.validated_data["valor"], quantidade)
        resultado = {
            "numero_parcelas": quantidade,
            "valor_parcela": parcelas[0],
            "valor_ultima": parcelas[-1],
            "parcelas": parcelas,
        }
        return resposta_ok(
            "Parcelas simuladas.",
            dict(ResultadoSimulacaoSerializer(resultado).data),
        )
