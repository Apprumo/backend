import logging

from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.comum.helpers.para_json import para_json
from apps.comum.helpers.resposta import resposta_erro, resposta_ok
from apps.contas.helpers.bancos import lista_de_bancos
from apps.financeiro.helpers.rotas import UUID_REGEX
from apps.financeiro.serializers.mensagem import MensagemFinanceiroSerializer
from apps.importacoes.models import Importacao, ModeloPlanilha, SituacaoImportacao
from apps.importacoes.serializers.importacoes import (
    CorrecaoSerializer,
    EnvioSerializer,
    PreviaSerializer,
    aplicar_correcao,
)
from apps.importacoes.services.classificacao import classificar, eh_entrada, totais
from apps.importacoes.services.confirmacao import (
    ErroConfirmacao,
    confirmar_importacao,
)
from apps.importacoes.services.leitura import (
    ErroLeitura,
    abrir_planilha,
    ano_do_nome,
    ler_arquivo,
    ler_automatico,
)
from apps.importacoes.services.mapeamento import (
    ler_com_mapeamento,
    preparar,
    previa_das_abas,
    sugerir,
)

logger = logging.getLogger(__name__)

MENSAGEM_NAO_ENCONTRADA = "Importação não encontrada."
SEM_LANCAMENTO_NO_AJUSTE = (
    "Nenhum lançamento com esse ajuste. Confira a linha do cabeçalho, as colunas "
    "e as abas escolhidas."
)
EXEMPLOS_NA_PREVIA = 20
RESPOSTA = {200: serializers.DictField(), 400: MensagemErroSerializer}


def _origem(importacao):
    if importacao.conta_id:
        return {"conta": {"id": importacao.conta_id, "nome": importacao.conta.apelido}}
    if importacao.cartao_id:
        return {"cartao": {"id": importacao.cartao_id, "nome": importacao.cartao.nome}}
    return {}


def _ler_com_ajuste(arquivo, mapeamento):
    """Planilha lida pelo mapeamento. Devolve (formato, lançamentos, mapeamento)."""
    formato, abas = abrir_planilha(arquivo)
    mapeamento = preparar(mapeamento, abas)
    brutas = ler_com_mapeamento(abas, mapeamento, ano_do_nome(arquivo.name))
    if not brutas:
        raise ErroLeitura(SEM_LANCAMENTO_NO_AJUSTE)
    return formato, brutas, mapeamento


def _modelo_que_serve(usuario, abas, ano):
    """Modelo salvo cujo cabeçalho bate com alguma aba do arquivo (o mais recente)."""
    modelos = ModeloPlanilha.objects.filter(usuario=usuario).order_by(
        "-atualizado_em", "-criado_em"
    )
    for modelo in modelos:
        blocos = modelo.mapeamento.get("blocos") or []
        tem_cabecalho = any(any((b.get("cabecalhos") or {}).values()) for b in blocos)
        if tem_cabecalho and ler_com_mapeamento(abas, modelo.mapeamento, ano):
            return modelo
    return None


def _salvar_modelo(usuario, nome, mapeamento):
    nome = nome.strip()
    modelo = ModeloPlanilha.objects.filter(usuario=usuario, nome__iexact=nome).first()
    if modelo is None:
        modelo = ModeloPlanilha(usuario=usuario, criado_por=usuario)
    modelo.nome = nome
    modelo.mapeamento = mapeamento
    modelo.atualizado_por = usuario
    modelo.save()
    return modelo


def _resumo(brutas):
    """Quantos lançamentos saem e os primeiros, para conferir antes de ler."""
    sem_sinal = all(b["valor"] >= 0 for b in brutas)
    exemplos = [
        {
            "aba": bruta.get("aba"),
            "data": bruta["data"],
            "descricao": bruta["descricao"],
            "valor": abs(bruta["valor"]),
            "entrada": eh_entrada(bruta, sem_sinal),
            "marcar": bruta.get("marcar", True),
        }
        for bruta in brutas[:EXEMPLOS_NA_PREVIA]
    ]
    return {
        "quantidade": len(brutas),
        "marcadas": sum(1 for b in brutas if b.get("marcar", True)),
        "exemplos": exemplos,
    }


def _modelo_json(modelo):
    return {
        "id": modelo.pk,
        "nome": modelo.nome,
        "mapeamento": modelo.mapeamento,
        "criado_em": modelo.criado_em,
        "atualizado_em": modelo.atualizado_em,
    }


def detalhe(importacao, com_linhas=True):
    dados = {
        "id": importacao.pk,
        "tipo": importacao.tipo,
        "conta": None,
        "cartao": None,
        **_origem(importacao),
        "periodo_inicio": importacao.periodo_inicio,
        "periodo_fim": importacao.periodo_fim,
        "formato": importacao.formato,
        "situacao": importacao.situacao,
        "quantidade": importacao.quantidade,
        "criado_em": importacao.criado_em,
        "confirmada_em": importacao.confirmada_em,
    }
    if com_linhas:
        dados["linhas"] = importacao.linhas
        dados["totais"] = totais(importacao)
    return para_json(dados)


class ImportacaoViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """J29 — enviar, revisar e confirmar extrato ou fatura."""

    serializer_class = EnvioSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    parser_classes = (MultiPartParser, FormParser, JSONParser)
    lookup_value_regex = UUID_REGEX

    def _buscar(self, request, pk, em_revisao=False):
        importacoes = Importacao.objects.filter(usuario=request.user, pk=pk)
        if em_revisao:
            importacoes = importacoes.filter(situacao=SituacaoImportacao.REVISAO)
        return importacoes.select_related("conta", "cartao").first()

    @extend_schema(responses={200: serializers.DictField()})
    def list(self, request):
        historico = Importacao.objects.filter(
            usuario=request.user, situacao=SituacaoImportacao.CONFIRMADA
        ).select_related("conta", "cartao")
        return resposta_ok(
            "Importações anteriores.",
            {"importacoes": [detalhe(i, com_linhas=False) for i in historico]},
        )

    @extend_schema(request=EnvioSerializer, responses=RESPOSTA)
    def create(self, request):
        corpo = EnvioSerializer(data=request.data, context={"usuario": request.user})
        if not corpo.is_valid():
            return resposta_erro(
                "Dados inválidos.", status.HTTP_400_BAD_REQUEST, corpo.errors
            )
        dados = corpo.validated_data
        mapeamento = dados.get("mapeamento")
        try:
            if mapeamento:
                formato, brutas, mapeamento = _ler_com_ajuste(
                    dados["arquivo"], mapeamento
                )
            else:
                formato, brutas = ler_arquivo(dados["arquivo"])
        except ErroLeitura as erro:
            return resposta_erro(
                str(erro), status.HTTP_400_BAD_REQUEST, {"arquivo": [str(erro)]}
            )
        datas = [bruta["data"] for bruta in brutas]
        importacao = Importacao(
            usuario=request.user,
            tipo=dados["tipo"],
            conta=dados["conta"],
            cartao=dados["cartao"],
            periodo_inicio=dados.get("periodo_inicio") or min(datas),
            periodo_fim=dados.get("periodo_fim") or max(datas),
            formato=formato,
            criado_por=request.user,
        )
        importacao.linhas = classificar(importacao, brutas)
        with transaction.atomic():
            importacao.save()
            if dados.get("salvar_modelo"):
                _salvar_modelo(request.user, dados["nome_modelo"], mapeamento)
        # Sem logar o conteúdo do extrato: só quantas linhas vieram.
        logger.info(
            "Extrato lido. id=%s linhas=%s", importacao.pk, len(importacao.linhas)
        )
        return resposta_ok(
            "Extrato lido. Revise antes de confirmar.",
            detalhe(importacao),
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(request=PreviaSerializer, responses=RESPOSTA)
    @action(detail=False, methods=["post"], url_path="previa-planilha")
    def previa_planilha(self, request):
        """Abas, sugestão de colunas e quantos lançamentos saem (não salva nada)."""
        corpo = PreviaSerializer(data=request.data)
        if not corpo.is_valid():
            return resposta_erro(
                "Dados inválidos.", status.HTTP_400_BAD_REQUEST, corpo.errors
            )
        arquivo = corpo.validated_data["arquivo"]
        mapeamento = corpo.validated_data.get("mapeamento")
        ano = ano_do_nome(arquivo.name)
        try:
            _, abas = abrir_planilha(arquivo)
        except ErroLeitura as erro:
            return resposta_erro(
                str(erro), status.HTTP_400_BAD_REQUEST, {"arquivo": [str(erro)]}
            )
        automatico = ler_automatico(abas, ano)
        procurar = not mapeamento and not corpo.validated_data["sem_modelo"]
        modelo = _modelo_que_serve(request.user, abas, ano) if procurar else None
        if mapeamento:
            usando, mapeamento = "ajuste", preparar(mapeamento, abas)
        elif modelo:
            usando, mapeamento = "modelo", modelo.mapeamento
        else:
            usando = "automatico"
        brutas = ler_com_mapeamento(abas, mapeamento, ano) if mapeamento else automatico
        return resposta_ok(
            "Prévia da planilha.",
            para_json(
                {
                    "abas": previa_das_abas(abas),
                    "ano": ano,
                    "sugestao": sugerir(abas, ano),
                    "modelo": _modelo_json(modelo) if modelo else None,
                    "automatico": {
                        "quantidade": len(automatico),
                        "marcadas": sum(1 for b in automatico if b.get("marcar", True)),
                    },
                    "usando": usando,
                    "mapeamento": mapeamento,
                    "resultado": _resumo(brutas),
                }
            ),
        )

    @extend_schema(
        responses={200: serializers.DictField(), 404: MensagemErroSerializer}
    )
    def retrieve(self, request, pk=None):
        importacao = self._buscar(request, pk)
        if importacao is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        return resposta_ok("Importação obtida.", detalhe(importacao))

    @extend_schema(
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer}
    )
    def destroy(self, request, pk=None):
        importacao = self._buscar(request, pk, em_revisao=True)
        if importacao is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        importacao.excluir_logicamente(por=request.user)
        return resposta_ok("Importação descartada.")

    @extend_schema(request=CorrecaoSerializer, responses=RESPOSTA)
    @action(detail=True, methods=["patch"], url_path=r"linhas/(?P<indice>\d+)")
    def corrigir(self, request, pk=None, indice=None):
        importacao = self._buscar(request, pk, em_revisao=True)
        if importacao is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        linhas = importacao.linhas
        posicao = int(indice)
        if posicao >= len(linhas):
            return resposta_erro("Linha não encontrada.", status.HTTP_404_NOT_FOUND)
        corpo = CorrecaoSerializer(
            data=request.data,
            context={"importacao": importacao, "linha": linhas[posicao]},
        )
        if not corpo.is_valid():
            return resposta_erro(
                "Dados inválidos.", status.HTTP_400_BAD_REQUEST, corpo.errors
            )
        aplicar_correcao(linhas[posicao], corpo.validated_data)
        importacao.linhas = linhas
        importacao.atualizado_por = request.user
        importacao.save()
        return resposta_ok("Linha corrigida.", detalhe(importacao))

    @extend_schema(
        request=serializers.Serializer,
        responses={200: serializers.DictField(), 404: MensagemErroSerializer},
    )
    @action(detail=True, methods=["post"], url_path="marcar")
    def marcar(self, request, pk=None):
        """Marcar todos ou desmarcar todos (as que não seriam criadas não mudam)."""
        importacao = self._buscar(request, pk, em_revisao=True)
        if importacao is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        marcar = bool(request.data.get("selecionada", True))
        for linha in importacao.linhas:
            if linha["situacao"] not in ("ja_lancado", "fora"):
                linha["selecionada"] = marcar
        importacao.save()
        return resposta_ok("Seleção atualizada.", detalhe(importacao))

    @extend_schema(
        request=None,
        responses={
            200: serializers.DictField(),
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path="confirmar")
    def confirmar(self, request, pk=None):
        importacao = self._buscar(request, pk, em_revisao=True)
        if importacao is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        try:
            with transaction.atomic():
                quantidade, compartilhadas = confirmar_importacao(
                    importacao, por=request.user
                )
        except ErroConfirmacao as erro:
            return resposta_erro(
                str(erro),
                status.HTTP_400_BAD_REQUEST,
                {"linhas": {str(k): v for k, v in erro.erros.items()}},
            )
        logger.info("Importação confirmada. id=%s", importacao.pk)
        mensagem = f"{quantidade} lançamento(s) importado(s)."
        if compartilhadas:
            mensagem += f" {compartilhadas} enviado(s) aos amigos para reconhecer."
        return resposta_ok(
            mensagem,
            {"quantidade": quantidade, "compartilhadas": compartilhadas},
        )


class BancosViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """Formatos lidos por banco (§13.2)."""

    serializer_class = serializers.Serializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)

    @extend_schema(responses={200: serializers.DictField()})
    def list(self, request):
        return resposta_ok("Bancos e formatos.", {"bancos": lista_de_bancos()})


class ModeloPlanilhaViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """Modelos de planilha salvos na importação."""

    serializer_class = serializers.Serializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    lookup_value_regex = UUID_REGEX

    @extend_schema(responses={200: serializers.DictField()})
    def list(self, request):
        modelos = ModeloPlanilha.objects.filter(usuario=request.user)
        return resposta_ok(
            "Modelos de planilha.",
            para_json({"modelos": [_modelo_json(m) for m in modelos]}),
        )

    @extend_schema(
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer}
    )
    def destroy(self, request, pk=None):
        modelo = ModeloPlanilha.objects.filter(usuario=request.user, pk=pk).first()
        if modelo is None:
            return resposta_erro("Modelo não encontrado.", status.HTTP_404_NOT_FOUND)
        modelo.excluir_logicamente(por=request.user)
        return resposta_ok("Modelo excluído.")
