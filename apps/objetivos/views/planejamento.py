import logging

from django.db import transaction
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.comum.helpers.resposta import resposta_erro, resposta_ok
from apps.financeiro.helpers.mes import mes_da_requisicao
from apps.objetivos.helpers.objetivos import objetivos_por_id
from apps.objetivos.serializers.planejamento import (
    ConfirmacaoSerializer,
    ConfirmacoesDoMesSerializer,
    PlanoSaidaSerializer,
    PlanoSerializer,
    ResultadoSimulacaoSerializer,
    SimulacaoSerializer,
)
from apps.objetivos.services.aportes import ErroObjetivo
from apps.objetivos.services.guardar_todo_mes import (
    confirmacoes_do_mes,
    confirmar,
    montar_plano,
    salvar_plano,
)
from apps.objetivos.services.simulador import simular

logger = logging.getLogger(__name__)

MENSAGEM_OBJETIVO_INVALIDO = "Objetivo não encontrado."


def _faltando(ids, encontrados):
    return [str(i) for i in ids if i not in encontrados]


class SimuladorViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """J17 — simulador (§11.2). Não salva nada."""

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
        itens = serializer.validated_data["itens"]
        ids = [item["objetivo"] for item in itens]
        objetivos = objetivos_por_id(request.user, ids)
        if _faltando(ids, objetivos):
            return resposta_erro(
                MENSAGEM_OBJETIVO_INVALIDO,
                status.HTTP_400_BAD_REQUEST,
                {"itens": [MENSAGEM_OBJETIVO_INVALIDO]},
            )
        resultado = simular(
            request.user,
            [(objetivos[item["objetivo"]], item["percentual"]) for item in itens],
            serializer.validated_data.get("renda"),
        )
        return resposta_ok(
            "Simulação feita. Nada foi salvo.",
            dict(ResultadoSimulacaoSerializer(resultado).data),
        )


class GuardarTodoMesViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """J17 — plano de guardar todo mês (§11.3)."""

    serializer_class = PlanoSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)

    @extend_schema(responses={200: PlanoSaidaSerializer})
    def retrieve(self, request):
        return resposta_ok(
            "Plano obtido com sucesso.",
            dict(PlanoSaidaSerializer(montar_plano(request.user)).data),
        )

    @extend_schema(
        request=PlanoSerializer,
        responses={200: PlanoSaidaSerializer, 400: MensagemErroSerializer},
    )
    def partial_update(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        itens = serializer.validated_data.get("itens")
        pares = None
        if itens is not None:
            ids = [item["objetivo"] for item in itens]
            objetivos = objetivos_por_id(request.user, ids)
            if _faltando(ids, objetivos):
                return resposta_erro(
                    MENSAGEM_OBJETIVO_INVALIDO,
                    status.HTTP_400_BAD_REQUEST,
                    {"itens": [MENSAGEM_OBJETIVO_INVALIDO]},
                )
            pares = [(objetivos[i["objetivo"]], i["valor_planejado"]) for i in itens]
        with transaction.atomic():
            salvar_plano(
                request.user,
                serializer.validated_data.get("dia_lembrete"),
                pares,
                por=request.user,
            )
        logger.info("Plano de guardar salvo. usuario=%s", request.user.pk)
        return resposta_ok(
            "Plano salvo.",
            dict(PlanoSaidaSerializer(montar_plano(request.user)).data),
        )


class ConfirmacoesViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """Confirmações do mês: confirmar, enviei outro valor, não enviei (e corrigir)."""

    serializer_class = ConfirmacaoSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)

    @extend_schema(
        parameters=[OpenApiParameter("mes", str, description="AAAA-MM; padrão: atual")],
        responses={200: ConfirmacoesDoMesSerializer, 400: MensagemErroSerializer},
    )
    def list(self, request):
        mes = mes_da_requisicao(request)
        if mes is None:
            return resposta_erro(
                "Mês inválido. Use AAAA-MM.",
                status.HTTP_400_BAD_REQUEST,
            )
        dados = ConfirmacoesDoMesSerializer(confirmacoes_do_mes(request.user, mes)).data
        return resposta_ok("Confirmações obtidas com sucesso.", dict(dados))

    @extend_schema(
        request=ConfirmacaoSerializer,
        responses={200: ConfirmacoesDoMesSerializer, 400: MensagemErroSerializer},
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        dados = serializer.validated_data
        objetivo = objetivos_por_id(request.user, [dados["objetivo"]]).get(
            dados["objetivo"]
        )
        if objetivo is None:
            return resposta_erro(MENSAGEM_OBJETIVO_INVALIDO, status.HTTP_404_NOT_FOUND)
        try:
            with transaction.atomic():
                confirmar(
                    request.user,
                    objetivo,
                    dados["mes"],
                    dados["situacao"],
                    dados.get("valor_enviado"),
                    por=request.user,
                )
        except ErroObjetivo as erro:
            return resposta_erro(
                str(erro),
                status.HTTP_400_BAD_REQUEST,
                {"valor_enviado": [str(erro)]},
            )
        logger.info("Confirmação registrada. objetivo=%s", objetivo.pk)
        resposta = ConfirmacoesDoMesSerializer(
            confirmacoes_do_mes(request.user, dados["mes"])
        ).data
        return resposta_ok("Confirmação registrada.", dict(resposta))
