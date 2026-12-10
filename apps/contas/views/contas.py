import logging

from django.db.models import Count, Max
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.comum.helpers.para_json import para_json
from apps.comum.helpers.resposta import resposta_erro, resposta_ok
from apps.contas.helpers.bancos import NOME_DO_BANCO, formatos
from apps.contas.models import ContaBancaria
from apps.contas.serializers.contas import ContaBancariaSerializer
from apps.financeiro.helpers.mes import mes_atual, somar_meses, ultimo_dia
from apps.financeiro.helpers.rotas import UUID_REGEX
from apps.financeiro.serializers.mensagem import MensagemFinanceiroSerializer
from apps.importacoes.models import Importacao, SituacaoImportacao

logger = logging.getLogger(__name__)

MENSAGEM_NAO_ENCONTRADA = "Conta não encontrada."


def detalhar(conta):
    confirmadas = Importacao.objects.filter(
        conta=conta, situacao=SituacaoImportacao.CONFIRMADA
    )
    ultima = confirmadas.order_by("-confirmada_em").first()
    fim_mes_passado = ultimo_dia(somar_meses(mes_atual(), -1))
    cobertura = confirmadas.aggregate(fim=Max("periodo_fim"), total=Count("id"))
    return para_json(
        {
            "id": conta.pk,
            "banco": conta.banco,
            "nome_banco": NOME_DO_BANCO.get(conta.banco, conta.banco),
            "tipo": conta.tipo,
            "apelido": conta.apelido,
            "formatos": formatos(conta.banco),
            "ultima_importacao": (
                {
                    "periodo_inicio": ultima.periodo_inicio,
                    "periodo_fim": ultima.periodo_fim,
                    "confirmada_em": ultima.confirmada_em,
                    "quantidade": ultima.quantidade,
                }
                if ultima
                else None
            ),
            "importacoes": cobertura["total"],
            # Aviso: o mês passado ainda não foi importado inteiro.
            "falta_importar_mes": (
                cobertura["fim"] is None or cobertura["fim"] < fim_mes_passado
            ),
            "criado_em": conta.criado_em,
        }
    )


class ContaBancariaViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """J28 — contas de onde vêm os extratos. Sem senha do banco."""

    serializer_class = ContaBancariaSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    lookup_value_regex = UUID_REGEX

    def _buscar(self, request, pk):
        return ContaBancaria.objects.filter(usuario=request.user, pk=pk).first()

    @extend_schema(responses={200: serializers.DictField()})
    def list(self, request):
        contas = ContaBancaria.objects.filter(usuario=request.user)
        return resposta_ok(
            "Contas obtidas com sucesso.", {"contas": [detalhar(c) for c in contas]}
        )

    @extend_schema(
        request=ContaBancariaSerializer,
        responses={201: serializers.DictField(), 400: MensagemErroSerializer},
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return resposta_erro(
                "Dados inválidos.", status.HTTP_400_BAD_REQUEST, serializer.errors
            )
        conta = serializer.save(usuario=request.user, criado_por=request.user)
        logger.info("Conta bancária criada. id=%s", conta.pk)
        return resposta_ok(
            "Conta cadastrada.", detalhar(conta), status=status.HTTP_201_CREATED
        )

    @extend_schema(
        responses={200: serializers.DictField(), 404: MensagemErroSerializer}
    )
    def retrieve(self, request, pk=None):
        conta = self._buscar(request, pk)
        if conta is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        return resposta_ok("Conta obtida com sucesso.", detalhar(conta))

    @extend_schema(
        request=ContaBancariaSerializer,
        responses={
            200: serializers.DictField(),
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    def partial_update(self, request, pk=None):
        conta = self._buscar(request, pk)
        if conta is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(conta, data=request.data, partial=True)
        if not serializer.is_valid():
            return resposta_erro(
                "Dados inválidos.", status.HTTP_400_BAD_REQUEST, serializer.errors
            )
        serializer.save(atualizado_por=request.user)
        return resposta_ok("Conta atualizada.", detalhar(conta))

    @extend_schema(
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer}
    )
    def destroy(self, request, pk=None):
        conta = self._buscar(request, pk)
        if conta is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        conta.excluir_logicamente(por=request.user)
        logger.info("Conta bancária excluída logicamente. id=%s", conta.pk)
        return resposta_ok(
            "Conta excluída. Os lançamentos importados continuam nas suas despesas."
        )
