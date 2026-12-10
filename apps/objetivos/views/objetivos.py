import logging

from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import generics, serializers, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.comum.helpers.resposta import resposta_erro, resposta_ok
from apps.financeiro.helpers.rotas import UUID_REGEX
from apps.financeiro.serializers.mensagem import MensagemFinanceiroSerializer
from apps.objetivos.helpers.objetivos import buscar_objetivo
from apps.objetivos.models import MovimentacaoObjetivo, Objetivo
from apps.objetivos.serializers.objetivos import (
    AlvoReservaSerializer,
    MovimentacaoSerializer,
    ObjetivoDetalheSerializer,
    ObjetivoSerializer,
    PreviaMediaSerializer,
    ValorSerializer,
)
from apps.objetivos.services.aportes import (
    ErroObjetivo,
    aportar,
    excluir_objetivo,
    resgatar,
)
from apps.objetivos.services.calculos import (
    ZERO,
    alvo_da_reserva,
    gastos_fixos_atuais,
    media_mensal,
    meses_restantes,
)
from apps.objetivos.services.consultas import objetivo_detalhado, objetivos_detalhados

logger = logging.getLogger(__name__)

MENSAGEM_NAO_ENCONTRADO = "Objetivo não encontrado."


class ObjetivoViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """J15, J16 — objetivos e reserva de emergência, com aporte e resgate."""

    serializer_class = ObjetivoSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    lookup_value_regex = UUID_REGEX

    def _detalhe(self, objetivo, com_historico=False):
        dados = dict(ObjetivoDetalheSerializer(objetivo_detalhado(objetivo)).data)
        if com_historico:
            historico = MovimentacaoObjetivo.objects.filter(objetivo=objetivo)
            dados["historico"] = MovimentacaoSerializer(historico, many=True).data
        return dados

    @extend_schema(
        responses={
            200: inline_serializer(
                "ListaObjetivos",
                {
                    "mensagem": serializers.CharField(),
                    "gastos_fixos_atuais": serializers.DecimalField(
                        max_digits=16, decimal_places=2
                    ),
                    "objetivos": ObjetivoDetalheSerializer(many=True),
                },
            ),
        },
    )
    def list(self, request):
        objetivos = objetivos_detalhados(request.user)
        logger.info("Objetivos listados. usuario=%s", request.user.pk)
        return resposta_ok(
            "Objetivos obtidos com sucesso.",
            {
                "gastos_fixos_atuais": str(gastos_fixos_atuais(request.user)),
                "objetivos": ObjetivoDetalheSerializer(objetivos, many=True).data,
            },
        )

    @extend_schema(
        request=ObjetivoSerializer,
        responses={201: ObjetivoDetalheSerializer, 400: MensagemErroSerializer},
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Objetivo recusado. campos=%s", list(serializer.errors))
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        ja_guardado = serializer.validated_data.pop("ja_guardado", None)
        with transaction.atomic():
            objetivo = serializer.save(usuario=request.user, criado_por=request.user)
            if ja_guardado:
                # O que já estava guardado antes não sai do saldo deste mês.
                aportar(
                    objetivo,
                    ja_guardado,
                    timezone.localdate(),
                    por=request.user,
                    tira_do_saldo=False,
                )
        logger.info("Objetivo criado. id=%s", objetivo.pk)
        return resposta_ok(
            "Objetivo criado.",
            self._detalhe(objetivo),
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(
        responses={200: ObjetivoDetalheSerializer, 404: MensagemErroSerializer},
    )
    def retrieve(self, request, pk=None):
        objetivo = buscar_objetivo(request.user, pk)
        if objetivo is None:
            logger.warning("Objetivo não encontrado. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        return resposta_ok(
            "Objetivo obtido com sucesso.",
            self._detalhe(objetivo, com_historico=True),
        )

    @extend_schema(
        request=ObjetivoSerializer,
        responses={
            200: ObjetivoDetalheSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    def partial_update(self, request, pk=None):
        objetivo = buscar_objetivo(request.user, pk)
        if objetivo is None:
            logger.warning("Objetivo não encontrado. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(objetivo, data=request.data, partial=True)
        if not serializer.is_valid():
            logger.warning(
                "Edição de objetivo recusada. campos=%s", list(serializer.errors)
            )
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        serializer.save(atualizado_por=request.user)
        logger.info("Objetivo editado. id=%s", objetivo.pk)
        return resposta_ok(
            "Objetivo atualizado.",
            self._detalhe(objetivo, com_historico=True),
        )

    @extend_schema(
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer},
    )
    def destroy(self, request, pk=None):
        objetivo = buscar_objetivo(request.user, pk)
        if objetivo is None:
            logger.warning("Objetivo não encontrado. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        with transaction.atomic():
            excluir_objetivo(objetivo, por=request.user)
        logger.info("Objetivo excluído logicamente. id=%s", objetivo.pk)
        return resposta_ok(
            "Objetivo excluído. O valor guardado voltou para o saldo do mês."
        )

    @extend_schema(
        request=ValorSerializer,
        responses={
            200: ObjetivoDetalheSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path="aportes")
    def aportes(self, request, pk=None):
        def guardar(objetivo, valor, data, por=None):
            tira = request.data.get("tira_do_saldo", True) not in (False, "false")
            return aportar(objetivo, valor, data, por=por, tira_do_saldo=tira)

        return self._movimentar(request, pk, guardar, "Valor guardado.")

    @extend_schema(
        request=ValorSerializer,
        responses={
            200: ObjetivoDetalheSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path="resgates")
    def resgates(self, request, pk=None):
        return self._movimentar(request, pk, resgatar, "Dinheiro resgatado.")

    def _movimentar(self, request, pk, operacao, mensagem):
        objetivo = buscar_objetivo(request.user, pk)
        if objetivo is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        corpo = ValorSerializer(data=request.data)
        if not corpo.is_valid():
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                corpo.errors,
            )
        try:
            with transaction.atomic():
                operacao(
                    objetivo,
                    corpo.validated_data["valor"],
                    corpo.validated_data.get("data"),
                    por=request.user,
                )
        except ErroObjetivo as erro:
            return resposta_erro(
                str(erro),
                status.HTTP_400_BAD_REQUEST,
                {"valor": [str(erro)]},
            )
        logger.info("Movimentação no objetivo. id=%s", objetivo.pk)
        return resposta_ok(mensagem, self._detalhe(objetivo, com_historico=True))


class AlvoReservaViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """Prévia do alvo da reserva antes de salvar (o front não multiplica nada)."""

    serializer_class = AlvoReservaSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)

    @extend_schema(
        parameters=[
            OpenApiParameter("modelo", str, description="3, 6, 12 ou personalizado"),
            OpenApiParameter("meses", int, required=False),
            OpenApiParameter("valor_fixo", str, required=False),
        ],
        responses={
            200: inline_serializer(
                "AlvoReserva",
                {
                    "mensagem": serializers.CharField(),
                    "gastos_fixos_atuais": serializers.DecimalField(
                        max_digits=16, decimal_places=2
                    ),
                    "valor_alvo": serializers.DecimalField(
                        max_digits=16, decimal_places=2
                    ),
                    "ja_existe": serializers.BooleanField(),
                },
            ),
            400: MensagemErroSerializer,
        },
    )
    def list(self, request):
        consulta = self.get_serializer(data=request.query_params)
        if not consulta.is_valid():
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                consulta.errors,
            )
        gastos = gastos_fixos_atuais(request.user)
        alvo = alvo_da_reserva(
            consulta.validated_data["modelo"],
            consulta.validated_data.get("meses"),
            consulta.validated_data.get("valor_fixo"),
            gastos,
        )
        ja_existe = Objetivo.objects.filter(
            usuario=request.user, tipo="reserva_emergencia"
        ).exists()
        return resposta_ok(
            "Alvo calculado.",
            {
                "gastos_fixos_atuais": str(gastos),
                "valor_alvo": str(alvo),
                "ja_existe": ja_existe,
            },
        )


class PreviaMediaViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """Média por mês de um objetivo novo, antes de salvar (§10.3)."""

    serializer_class = PreviaMediaSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)

    @extend_schema(
        parameters=[
            OpenApiParameter("valor_alvo", str),
            OpenApiParameter("data_alvo", str, description="AAAA-MM"),
        ],
        responses={
            200: inline_serializer(
                "PreviaMedia",
                {
                    "mensagem": serializers.CharField(),
                    "media_mensal": serializers.DecimalField(
                        max_digits=16, decimal_places=2, allow_null=True
                    ),
                    "meses_restantes": serializers.IntegerField(allow_null=True),
                },
            ),
            400: MensagemErroSerializer,
        },
    )
    def list(self, request):
        consulta = self.get_serializer(data=request.query_params)
        if not consulta.is_valid():
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                consulta.errors,
            )
        hoje = timezone.localdate()
        alvo = consulta.validated_data["valor_alvo"]
        data_alvo = consulta.validated_data["data_alvo"]
        media = media_mensal(alvo, ZERO, data_alvo, hoje)
        return resposta_ok(
            "Média calculada.",
            {
                "media_mensal": str(media) if media is not None else None,
                "meses_restantes": meses_restantes(data_alvo, hoje),
            },
        )
