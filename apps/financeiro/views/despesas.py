import logging

from django.db import transaction
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import generics, serializers, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.amigos.serializers.amigos import CompartilhamentoSerializer
from apps.amigos.services.compartilhamento import (
    compartilhar,
    descompartilhar,
    refazer,
    resumo,
)
from apps.amigos.services.divisao import ErroDivisao
from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.comum.helpers.para_json import para_json
from apps.comum.helpers.resposta import resposta_erro, resposta_ok
from apps.financeiro.enums.forma_pagamento import (
    FORMAS_NO_CARTAO,
    FORMAS_PAGAS_NA_HORA,
    FormaPagamento,
)
from apps.financeiro.enums.repeticao import Repeticao
from apps.financeiro.helpers.despesas import (
    buscar_despesa,
    buscar_pagamento,
    campos_alterados,
    mes_padrao,
)
from apps.financeiro.helpers.mes import (
    formatar_mes,
    mes_atual,
    mes_da_requisicao,
    primeiro_dia,
)
from apps.financeiro.helpers.rotas import UUID_REGEX
from apps.financeiro.models import PagamentoDespesa
from apps.financeiro.serializers.despesas import DespesaSerializer
from apps.financeiro.serializers.despesas_do_mes import DespesaDoMesSerializer
from apps.financeiro.serializers.mensagem import MensagemFinanceiroSerializer
from apps.financeiro.serializers.mes import MesSerializer
from apps.financeiro.services.despesas_do_mes import (
    despesas_do_mes,
    ocorre_no_mes,
    ocorrencia,
)
from apps.parcelamentos.services.parcelas import (
    ErroParcelas,
    gerar_parcelas,
    remover_parcelas,
    tem_parcela_paga,
)

logger = logging.getLogger(__name__)

MENSAGEM_NAO_ENCONTRADA = "Despesa não encontrada."
MENSAGEM_MES_INVALIDO = "Mês inválido. Use AAAA-MM."
MENSAGEM_PAGA_NO_CARTAO = (
    "Despesa no cartão é paga pela fatura do cartão (ou parcela a parcela)."
)
MENSAGEM_PARCELAS_PAGAS = (
    "Esta compra já tem parcelas pagas: não dá para mudar a forma, o cartão nem a data."
)
CAMPOS_DA_DIVISAO = ["valor", "data", "forma_pagamento", "numero_parcelas", "cartao"]
PARAMETRO_MES = OpenApiParameter(
    "mes",
    str,
    description="Mês no formato AAAA-MM. Sem ele, o mês atual.",
)


class DespesaViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = DespesaSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    lookup_value_regex = UUID_REGEX

    def _com_compartilhamento(self, despesa, dados):
        dados = dict(dados)
        dados["compartilhamento"] = para_json(resumo(despesa))
        return dados

    def _ler_compartilhamento(self, request):
        """`(presente, dados, erros)`. `null` no body desfaz o compartilhamento."""
        if "compartilhamento" not in request.data:
            return False, None, None
        bruto = request.data["compartilhamento"]
        if bruto is None:
            return True, None, None
        corpo = CompartilhamentoSerializer(
            data=bruto, context={"usuario": request.user}
        )
        if not corpo.is_valid():
            return True, None, {"compartilhamento": corpo.errors}
        return True, corpo.validated_data, None

    def _aplicar_compartilhamento(self, despesa, presente, dados, mudou, por):
        if presente and dados is None:
            descompartilhar(despesa, por=por)
        elif presente:
            compartilhar(
                despesa,
                dados["divisao"],
                dados["amizades"],
                dados["partes"],
                por=por,
            )
        elif mudou:
            # Valor, data ou divisão mudaram: os amigos reconhecem de novo (§7.4).
            refazer(despesa, por=por)

    @extend_schema(
        parameters=[PARAMETRO_MES],
        responses={
            200: inline_serializer(
                "ListaDespesasDoMes",
                {
                    "mensagem": serializers.CharField(),
                    "mes": serializers.CharField(),
                    "despesas": DespesaDoMesSerializer(many=True),
                },
            ),
            400: MensagemErroSerializer,
        },
    )
    def list(self, request):
        mes = mes_da_requisicao(request)
        if mes is None:
            return resposta_erro(MENSAGEM_MES_INVALIDO, status.HTTP_400_BAD_REQUEST)
        ocorrencias = despesas_do_mes(request.user, mes)
        logger.info("Despesas do mês listadas. usuario=%s", request.user.pk)
        return resposta_ok(
            "Despesas obtidas com sucesso.",
            {
                "mes": formatar_mes(mes),
                "despesas": DespesaDoMesSerializer(ocorrencias, many=True).data,
            },
        )

    @extend_schema(
        request=DespesaSerializer,
        responses={201: DespesaSerializer, 400: MensagemErroSerializer},
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Despesa recusada. campos=%s", list(serializer.errors))
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        presente, divisao, erros = self._ler_compartilhamento(request)
        if erros:
            return resposta_erro("Dados inválidos.", status.HTTP_400_BAD_REQUEST, erros)
        try:
            with transaction.atomic():
                despesa = serializer.save(usuario=request.user, criado_por=request.user)
                if despesa.forma_pagamento == FormaPagamento.PARCELADO:
                    gerar_parcelas(despesa, por=request.user)
                self._aplicar_compartilhamento(
                    despesa, presente, divisao, False, request.user
                )
        except ErroParcelas as erro:
            return resposta_erro(str(erro), status.HTTP_400_BAD_REQUEST)
        except ErroDivisao as erro:
            return resposta_erro(
                str(erro),
                status.HTTP_400_BAD_REQUEST,
                {"compartilhamento": {erro.campo: [str(erro)]}},
            )
        logger.info("Despesa criada. id=%s", despesa.pk)
        mensagem = "Despesa registrada."
        if presente and divisao:
            mensagem = "Despesa registrada e enviada aos amigos para reconhecer."
        return resposta_ok(
            mensagem,
            self._com_compartilhamento(despesa, serializer.data),
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(responses={200: DespesaSerializer, 404: MensagemErroSerializer})
    def retrieve(self, request, pk=None):
        despesa = buscar_despesa(request.user, pk)
        if despesa is None:
            logger.warning("Despesa não encontrada. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        return resposta_ok(
            "Despesa obtida com sucesso.",
            self._com_compartilhamento(despesa, self.get_serializer(despesa).data),
        )

    @extend_schema(
        request=DespesaSerializer,
        responses={
            200: DespesaSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    def partial_update(self, request, pk=None):
        despesa = buscar_despesa(request.user, pk)
        if despesa is None:
            logger.warning("Despesa não encontrada. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(despesa, data=request.data, partial=True)
        if not serializer.is_valid():
            logger.warning(
                "Edição de despesa recusada. campos=%s", list(serializer.errors)
            )
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )
        dados = serializer.validated_data
        era_parcelado = despesa.forma_pagamento == FormaPagamento.PARCELADO
        if (
            era_parcelado
            and campos_alterados(despesa, dados, ["forma_pagamento", "cartao", "data"])
            and tem_parcela_paga(despesa)
        ):
            return resposta_erro(MENSAGEM_PARCELAS_PAGAS, status.HTTP_400_BAD_REQUEST)
        regerar = campos_alterados(
            despesa,
            dados,
            ["forma_pagamento", "valor", "numero_parcelas", "cartao", "data"],
        )
        mudou_divisao = campos_alterados(despesa, dados, CAMPOS_DA_DIVISAO)
        presente, divisao, erros = self._ler_compartilhamento(request)
        if erros:
            return resposta_erro("Dados inválidos.", status.HTTP_400_BAD_REQUEST, erros)
        extras = {"atualizado_por": request.user}
        if dados.get("repeticao") == Repeticao.VARIAVEL:
            extras["encerrada_em"] = None
        try:
            with transaction.atomic():
                serializer.save(**extras)
                if despesa.forma_pagamento == FormaPagamento.PARCELADO:
                    if regerar or not era_parcelado:
                        gerar_parcelas(despesa, por=request.user)
                elif era_parcelado:
                    remover_parcelas(despesa, por=request.user)
                self._aplicar_compartilhamento(
                    despesa, presente, divisao, mudou_divisao, request.user
                )
        except ErroParcelas as erro:
            return resposta_erro(str(erro), status.HTTP_400_BAD_REQUEST)
        except ErroDivisao as erro:
            return resposta_erro(
                str(erro),
                status.HTTP_400_BAD_REQUEST,
                {"compartilhamento": {erro.campo: [str(erro)]}},
            )
        logger.info("Despesa editada. id=%s", despesa.pk)
        return resposta_ok(
            "Despesa atualizada.",
            self._com_compartilhamento(despesa, serializer.data),
        )

    @extend_schema(
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer},
    )
    def destroy(self, request, pk=None):
        despesa = buscar_despesa(request.user, pk)
        if despesa is None:
            logger.warning("Despesa não encontrada. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        despesa.excluir_logicamente(por=request.user)
        logger.info("Despesa excluída logicamente. id=%s", despesa.pk)
        return resposta_ok("Despesa excluída.")

    @extend_schema(
        request=MesSerializer,
        responses={
            200: DespesaDoMesSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path="pagar")
    def pagar(self, request, pk=None):
        despesa = buscar_despesa(request.user, pk)
        if despesa is None:
            logger.warning("Despesa não encontrada. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        if despesa.forma_pagamento in FORMAS_PAGAS_NA_HORA:
            return resposta_erro(
                "Despesa à vista ou no vale já nasce paga.",
                status.HTTP_400_BAD_REQUEST,
            )
        if despesa.forma_pagamento in FORMAS_NO_CARTAO:
            return resposta_erro(MENSAGEM_PAGA_NO_CARTAO, status.HTTP_400_BAD_REQUEST)
        corpo = MesSerializer(data=request.data)
        if not corpo.is_valid():
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                corpo.errors,
            )
        mes = mes_padrao(despesa, corpo.validated_data.get("mes"))
        if not ocorre_no_mes(despesa, mes):
            return resposta_erro(
                "Esta despesa não vale nesse mês.",
                status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            if buscar_pagamento(despesa, mes) is None:
                PagamentoDespesa.objects.create(
                    despesa=despesa,
                    mes_referencia=mes,
                    criado_por=request.user,
                )
        logger.info("Despesa marcada como paga. id=%s", despesa.pk)
        dados = DespesaDoMesSerializer(ocorrencia(despesa, mes)).data
        return resposta_ok("Despesa marcada como paga.", dict(dados))

    @extend_schema(
        request=MesSerializer,
        responses={
            200: DespesaDoMesSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path="desfazer-pagamento")
    def desfazer_pagamento(self, request, pk=None):
        despesa = buscar_despesa(request.user, pk)
        if despesa is None:
            logger.warning("Despesa não encontrada. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        if despesa.forma_pagamento in FORMAS_PAGAS_NA_HORA:
            return resposta_erro(
                "Despesa à vista ou no vale é sempre paga.",
                status.HTTP_400_BAD_REQUEST,
            )
        if despesa.forma_pagamento in FORMAS_NO_CARTAO:
            return resposta_erro(MENSAGEM_PAGA_NO_CARTAO, status.HTTP_400_BAD_REQUEST)
        corpo = MesSerializer(data=request.data)
        if not corpo.is_valid():
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                corpo.errors,
            )
        mes = mes_padrao(despesa, corpo.validated_data.get("mes"))
        if not ocorre_no_mes(despesa, mes):
            return resposta_erro(
                "Esta despesa não vale nesse mês.",
                status.HTTP_400_BAD_REQUEST,
            )
        pagamento = buscar_pagamento(despesa, mes)
        if pagamento is not None:
            pagamento.excluir_logicamente(por=request.user)
        logger.info("Marca de paga removida. id=%s", despesa.pk)
        dados = DespesaDoMesSerializer(ocorrencia(despesa, mes)).data
        return resposta_ok("Marca de paga removida.", dict(dados))

    @extend_schema(
        request=MesSerializer,
        responses={
            200: DespesaSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path="encerrar")
    def encerrar(self, request, pk=None):
        despesa = buscar_despesa(request.user, pk)
        if despesa is None:
            logger.warning("Despesa não encontrada. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        if despesa.repeticao != Repeticao.FIXA:
            return resposta_erro(
                "Só despesa fixa pode ser encerrada.",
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
        if mes < primeiro_dia(despesa.data):
            return resposta_erro(
                "O último mês não pode ser antes do primeiro.",
                status.HTTP_400_BAD_REQUEST,
            )
        despesa.encerrada_em = mes
        despesa.atualizado_por = request.user
        despesa.save(update_fields=["encerrada_em", "atualizado_por"])
        logger.info("Despesa fixa encerrada. id=%s", despesa.pk)
        return resposta_ok(
            "Despesa fixa encerrada.",
            dict(self.get_serializer(despesa).data),
        )
