import logging

from django.db import transaction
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
from apps.investimentos.helpers.investimentos import buscar_investimento
from apps.investimentos.models import Investimento, MovimentacaoInvestimento
from apps.investimentos.serializers.investimentos import (
    AporteSerializer,
    AtualizacaoSerializer,
    DemonstrativoSerializer,
    InvestimentoDetalheSerializer,
    InvestimentoSerializer,
    MovimentacaoInvestimentoSerializer,
    ResgateSerializer,
)
from apps.investimentos.services.carteira import demonstrativo, detalhar
from apps.investimentos.services.operacoes import (
    ErroInvestimento,
    aportar,
    atualizar_valor,
    cadastrar,
    encerrar_ativo,
    resgatar,
)

logger = logging.getLogger(__name__)

MENSAGEM_NAO_ENCONTRADO = "Ativo não encontrado."
STATUS_DA_LISTA = ("ativo", "encerrado", "todos")


def _dados_invalidos(erros):
    return resposta_erro("Dados inválidos.", status.HTTP_400_BAD_REQUEST, erros)


def _recusado(erro):
    return resposta_erro(
        str(erro),
        status.HTTP_400_BAD_REQUEST,
        {erro.campo: [str(erro)]},
    )


def _nao_encontrado(pk):
    logger.warning("Ativo não encontrado. id=%s", pk)
    return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)


class InvestimentoViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """J18, J19 — ativos da carteira e suas movimentações."""

    serializer_class = InvestimentoSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    lookup_value_regex = UUID_REGEX

    def _detalhe(self, ativo):
        dados = dict(InvestimentoDetalheSerializer(detalhar(ativo)).data)
        historico = MovimentacaoInvestimento.objects.filter(investimento=ativo)
        dados["historico"] = MovimentacaoInvestimentoSerializer(
            historico, many=True
        ).data
        return dados

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "status",
                str,
                required=False,
                description="ativo (padrão), encerrado ou todos",
            ),
        ],
        responses={
            200: inline_serializer(
                "ListaInvestimentos",
                {
                    "mensagem": serializers.CharField(),
                    "investimentos": InvestimentoDetalheSerializer(many=True),
                },
            ),
            400: MensagemErroSerializer,
        },
    )
    def list(self, request):
        filtro = request.query_params.get("status", "ativo")
        if filtro not in STATUS_DA_LISTA:
            return _dados_invalidos({"status": ["Use ativo, encerrado ou todos."]})
        ativos = Investimento.objects.filter(usuario=request.user)
        if filtro != "todos":
            ativos = ativos.filter(status=filtro)
        logger.info("Investimentos listados. usuario=%s", request.user.pk)
        return resposta_ok(
            "Investimentos obtidos com sucesso.",
            {
                "investimentos": InvestimentoDetalheSerializer(
                    [detalhar(a) for a in ativos], many=True
                ).data
            },
        )

    @extend_schema(
        request=InvestimentoSerializer,
        responses={201: InvestimentoDetalheSerializer, 400: MensagemErroSerializer},
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Ativo recusado. campos=%s", list(serializer.errors))
            return _dados_invalidos(serializer.errors)
        dados = dict(serializer.validated_data)
        tira_do_saldo = dados.pop("tira_do_saldo", True)
        try:
            with transaction.atomic():
                ativo = cadastrar(request.user, dados, tira_do_saldo, por=request.user)
        except ErroInvestimento as erro:
            return _recusado(erro)
        logger.info("Ativo cadastrado. id=%s", ativo.pk)
        return resposta_ok(
            "Ativo cadastrado.", self._detalhe(ativo), status=status.HTTP_201_CREATED
        )

    @extend_schema(
        responses={200: InvestimentoDetalheSerializer, 404: MensagemErroSerializer},
    )
    def retrieve(self, request, pk=None):
        ativo = buscar_investimento(request.user, pk)
        if ativo is None:
            return _nao_encontrado(pk)
        return resposta_ok("Ativo obtido com sucesso.", self._detalhe(ativo))

    @extend_schema(
        request=InvestimentoSerializer,
        responses={
            200: InvestimentoDetalheSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    def partial_update(self, request, pk=None):
        ativo = buscar_investimento(request.user, pk)
        if ativo is None:
            return _nao_encontrado(pk)
        serializer = self.get_serializer(ativo, data=request.data, partial=True)
        if not serializer.is_valid():
            logger.warning(
                "Edição de ativo recusada. campos=%s", list(serializer.errors)
            )
            return _dados_invalidos(serializer.errors)
        serializer.save(atualizado_por=request.user)
        logger.info("Ativo editado. id=%s", ativo.pk)
        return resposta_ok("Ativo atualizado.", self._detalhe(ativo))

    @extend_schema(
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer},
    )
    def destroy(self, request, pk=None):
        """Para cadastro errado: o ativo e o que ele tirou do saldo deixam de contar."""
        ativo = buscar_investimento(request.user, pk)
        if ativo is None:
            return _nao_encontrado(pk)
        ativo.excluir_logicamente(por=request.user)
        logger.info("Ativo excluído logicamente. id=%s", ativo.pk)
        return resposta_ok("Ativo excluído.")

    @extend_schema(
        request=AporteSerializer,
        responses={
            200: InvestimentoDetalheSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path="aportes")
    def aportes(self, request, pk=None):
        return self._movimentar(
            request,
            pk,
            AporteSerializer,
            lambda ativo, d: aportar(
                ativo,
                d["valor"],
                d.get("data"),
                d.get("tira_do_saldo", True),
                por=request.user,
            ),
            "Aporte registrado.",
        )

    @extend_schema(
        request=ResgateSerializer,
        responses={
            200: InvestimentoDetalheSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path="resgates")
    def resgates(self, request, pk=None):
        return self._movimentar(
            request,
            pk,
            ResgateSerializer,
            lambda ativo, d: resgatar(
                ativo, d["valor"], d.get("data"), por=request.user
            ),
            "Resgate registrado. O valor voltou para o saldo do mês.",
        )

    @extend_schema(
        request=AtualizacaoSerializer,
        responses={
            200: InvestimentoDetalheSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path="atualizacoes")
    def atualizacoes(self, request, pk=None):
        return self._movimentar(
            request,
            pk,
            AtualizacaoSerializer,
            lambda ativo, d: atualizar_valor(
                ativo, d["valor_atual"], d.get("data"), por=request.user
            ),
            "Valor atualizado.",
        )

    @extend_schema(
        request=None,
        responses={
            200: InvestimentoDetalheSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path="encerrar")
    def encerrar(self, request, pk=None):
        ativo = buscar_investimento(request.user, pk)
        if ativo is None:
            return _nao_encontrado(pk)
        try:
            with transaction.atomic():
                encerrar_ativo(ativo, por=request.user)
        except ErroInvestimento as erro:
            return _recusado(erro)
        logger.info("Ativo encerrado. id=%s", ativo.pk)
        return resposta_ok(
            "Ativo encerrado. O valor atual voltou para o saldo do mês.",
            self._detalhe(ativo),
        )

    def _movimentar(self, request, pk, classe_corpo, operacao, mensagem):
        ativo = buscar_investimento(request.user, pk)
        if ativo is None:
            return _nao_encontrado(pk)
        corpo = classe_corpo(data=request.data)
        if not corpo.is_valid():
            return _dados_invalidos(corpo.errors)
        try:
            with transaction.atomic():
                operacao(ativo, corpo.validated_data)
        except ErroInvestimento as erro:
            return _recusado(erro)
        logger.info("Movimentação no ativo. id=%s", ativo.pk)
        return resposta_ok(mensagem, self._detalhe(ativo))


class DemonstrativoViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """J20 — totais, rentabilidade e distribuição da carteira (somente leitura)."""

    serializer_class = DemonstrativoSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)

    @extend_schema(responses={200: DemonstrativoSerializer})
    def list(self, request):
        dados = DemonstrativoSerializer(demonstrativo(request.user)).data
        logger.info("Demonstrativo da carteira. usuario=%s", request.user.pk)
        return resposta_ok("Demonstrativo da carteira.", dados)


