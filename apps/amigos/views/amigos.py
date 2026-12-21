import logging

from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.amigos.enums.tipos import SituacaoAmizade, SituacaoParticipacao
from apps.amigos.helpers.amizades import buscar_amizade_aceita, convites_recebidos
from apps.amigos.models import Amizade
from apps.amigos.serializers.amigos import (
    AcertoSerializer,
    ConviteSerializer,
    ReconhecerSerializer,
    SimularDivisaoSerializer,
)
from apps.amigos.services import amizades as servico_amizades
from apps.amigos.services.consultas import (
    despesas_com,
    montar_amigos,
    montar_enviados,
    montar_recebidos,
    pedidos_enviados,
    pedidos_recebidos,
)
from apps.amigos.services.divisao import ErroDivisao, calcular_partes
from apps.amigos.services.saldos import ErroAcerto, acertar
from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.comum.helpers.para_json import para_json
from apps.comum.helpers.resposta import resposta_erro, resposta_ok
from apps.financeiro.helpers.rotas import UUID_REGEX
from apps.financeiro.models import Categoria
from apps.financeiro.serializers.mensagem import MensagemFinanceiroSerializer
from apps.notificacoes.enums.tipos import TipoNotificacao
from apps.notificacoes.services import notificar

logger = logging.getLogger(__name__)
ROTA_AMIGOS = "/amigos"

MENSAGEM_CONVITE = "Convite enviado. Se a pessoa tiver conta, ela vai ver o pedido."
MENSAGEM_AMIGO = "Amigo não encontrado."
MENSAGEM_CONVITE_NAO_ENCONTRADO = "Convite não encontrado."
MENSAGEM_PEDIDO = "Pedido não encontrado."
RESPOSTA_GENERICA = {200: serializers.DictField(), 400: MensagemErroSerializer}


class Base(viewsets.ViewSet, generics.GenericAPIView):
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    lookup_value_regex = UUID_REGEX
    serializer_class = serializers.Serializer


def _invalido(erros):
    return resposta_erro("Dados inválidos.", status.HTTP_400_BAD_REQUEST, erros)


def _nao_encontrado(mensagem):
    return resposta_erro(mensagem, status.HTTP_404_NOT_FOUND)


class AmigosViewSet(Base):
    """J26 — amigos com saldos, despesas divididas, acertos e remoção."""

    @extend_schema(responses={200: serializers.DictField()})
    def list(self, request):
        logger.info("Amigos listados. usuario=%s", request.user.pk)
        return resposta_ok(
            "Amigos obtidos com sucesso.", para_json(montar_amigos(request.user))
        )

    @extend_schema(
        responses={200: serializers.DictField(), 404: MensagemErroSerializer}
    )
    @action(detail=True, methods=["get"], url_path="despesas")
    def despesas(self, request, pk=None):
        amizade = buscar_amizade_aceita(request.user, pk)
        if amizade is None:
            return _nao_encontrado(MENSAGEM_AMIGO)
        return resposta_ok(
            "Despesas divididas obtidas.",
            para_json(despesas_com(amizade, request.user)),
        )

    @extend_schema(
        request=AcertoSerializer,
        responses={
            200: serializers.DictField(),
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path="acertos")
    def acertos(self, request, pk=None):
        amizade = buscar_amizade_aceita(request.user, pk)
        if amizade is None:
            return _nao_encontrado(MENSAGEM_AMIGO)
        corpo = AcertoSerializer(data=request.data)
        if not corpo.is_valid():
            return _invalido(corpo.errors)
        try:
            with transaction.atomic():
                acertar(
                    amizade,
                    request.user,
                    corpo.validated_data["valor"],
                    corpo.validated_data.get("data") or timezone.localdate(),
                    por=request.user,
                )
        except ErroAcerto as erro:
            return resposta_erro(
                str(erro), status.HTTP_400_BAD_REQUEST, {"valor": [str(erro)]}
            )
        logger.info("Acerto registrado. amizade=%s", amizade.pk)
        return resposta_ok(
            "Acerto registrado. Não entra como renda.",
            para_json(despesas_com(amizade, request.user)),
        )

    @extend_schema(
        request=None,
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer},
    )
    @action(detail=True, methods=["post"], url_path="remover")
    def remover(self, request, pk=None):
        amizade = buscar_amizade_aceita(request.user, pk)
        if amizade is None:
            return _nao_encontrado(MENSAGEM_AMIGO)
        with transaction.atomic():
            servico_amizades.remover(amizade, request.user)
        logger.info("Amizade removida. id=%s", amizade.pk)
        return resposta_ok(
            "Amigo removido. O que aguardava resposta voltou inteiro para quem lançou."
        )


class ConvitesViewSet(Base):
    """J26 — convites por e-mail (a resposta não revela se a conta existe)."""

    serializer_class = ConviteSerializer

    @extend_schema(
        request=ConviteSerializer,
        responses={200: MensagemFinanceiroSerializer, 400: MensagemErroSerializer},
    )
    def create(self, request):
        corpo = ConviteSerializer(data=request.data)
        if not corpo.is_valid():
            return _invalido(corpo.errors)
        email = corpo.validated_data["email"]
        if email.strip().lower() == request.user.email.lower():
            return _invalido({"email": ["Use o e-mail de outra pessoa."]})
        servico_amizades.convidar(request.user, email, por=request.user)
        logger.info("Convite de amizade. usuario=%s", request.user.pk)
        return resposta_ok(MENSAGEM_CONVITE)

    def _recebido(self, request, pk):
        return convites_recebidos(request.user).filter(pk=pk).first()

    @extend_schema(
        request=None,
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer},
    )
    @action(detail=True, methods=["post"], url_path="aceitar")
    def aceitar(self, request, pk=None):
        convite = self._recebido(request, pk)
        if convite is None:
            return _nao_encontrado(MENSAGEM_CONVITE_NAO_ENCONTRADO)
        servico_amizades.responder(convite, request.user, aceitar=True)
        return resposta_ok("Convite aceito. Agora vocês podem dividir despesas.")

    @extend_schema(
        request=None,
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer},
    )
    @action(detail=True, methods=["post"], url_path="recusar")
    def recusar(self, request, pk=None):
        convite = self._recebido(request, pk)
        if convite is None:
            return _nao_encontrado(MENSAGEM_CONVITE_NAO_ENCONTRADO)
        servico_amizades.responder(convite, request.user, aceitar=False)
        return resposta_ok("Convite recusado.")

    @extend_schema(
        request=None,
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer},
    )
    @action(detail=True, methods=["post"], url_path="cancelar")
    def cancelar(self, request, pk=None):
        convite = Amizade.objects.filter(
            pk=pk, solicitante=request.user, situacao=SituacaoAmizade.PENDENTE
        ).first()
        if convite is None:
            return _nao_encontrado(MENSAGEM_CONVITE_NAO_ENCONTRADO)
        servico_amizades.cancelar(convite, request.user)
        return resposta_ok("Convite cancelado.")


class CompartilhadasViewSet(Base):
    """J26, J27 — reconhecer, não reconhecer e lembrar."""

    @extend_schema(responses={200: serializers.DictField()})
    @action(detail=False, methods=["get"], url_path="recebidas")
    def recebidas(self, request):
        return resposta_ok(
            "Pedidos para reconhecer.",
            {"pedidos": para_json(montar_recebidos(request.user))},
        )

    @extend_schema(responses={200: serializers.DictField()})
    @action(detail=False, methods=["get"], url_path="enviadas")
    def enviadas(self, request):
        return resposta_ok(
            "Aguardando os amigos.",
            {"pedidos": para_json(montar_enviados(request.user))},
        )

    @extend_schema(
        request=ReconhecerSerializer,
        responses={
            200: MensagemFinanceiroSerializer,
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path="reconhecer")
    def reconhecer(self, request, pk=None):
        pedido = pedidos_recebidos(request.user).filter(pk=pk).first()
        if pedido is None:
            return _nao_encontrado(MENSAGEM_PEDIDO)
        corpo = ReconhecerSerializer(data=request.data)
        if not corpo.is_valid():
            return _invalido(corpo.errors)
        categoria = Categoria.objects.filter(
            usuario=request.user, pk=corpo.validated_data["categoria"]
        ).first()
        if categoria is None:
            return _invalido({"categoria": ["Categoria não encontrada."]})
        pedido.situacao = SituacaoParticipacao.RECONHECIDA
        pedido.categoria_participante = categoria
        pedido.respondido_em = timezone.now()
        pedido.atualizado_por = request.user
        pedido.save()
        logger.info("Despesa compartilhada reconhecida. id=%s", pedido.pk)
        notificar(
            pedido.compartilhamento.despesa.usuario,
            TipoNotificacao.DESPESA_RECONHECIDA,
            f"{request.user.nome} reconheceu a despesa compartilhada.",
            rota=ROTA_AMIGOS,
        )
        return resposta_ok("Despesa reconhecida. Sua parte entrou nas suas despesas.")

    @extend_schema(
        request=None,
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer},
    )
    @action(detail=True, methods=["post"], url_path="nao-reconhecer")
    def nao_reconhecer(self, request, pk=None):
        pedido = pedidos_recebidos(request.user).filter(pk=pk).first()
        if pedido is None:
            return _nao_encontrado(MENSAGEM_PEDIDO)
        pedido.situacao = SituacaoParticipacao.NAO_RECONHECIDA
        pedido.respondido_em = timezone.now()
        pedido.atualizado_por = request.user
        pedido.save()
        logger.info("Despesa compartilhada não reconhecida. id=%s", pedido.pk)
        notificar(
            pedido.compartilhamento.despesa.usuario,
            TipoNotificacao.DESPESA_NAO_RECONHECIDA,
            f"{request.user.nome} não reconheceu a despesa compartilhada.",
            rota=ROTA_AMIGOS,
        )
        return resposta_ok("Pronto. Quem lançou vai ver que você não reconheceu.")

    @extend_schema(
        request=None,
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer},
    )
    @action(detail=True, methods=["post"], url_path="lembrar")
    def lembrar(self, request, pk=None):
        pedido = pedidos_enviados(request.user).filter(pk=pk).first()
        if pedido is None:
            return _nao_encontrado(MENSAGEM_PEDIDO)
        pedido.lembrete_enviado_em = timezone.now()
        pedido.atualizado_por = request.user
        pedido.save()
        return resposta_ok("Lembrete enviado.")


class SimularDivisaoViewSet(Base):
    """J27 — partes antes de salvar (o cliente não divide nada)."""

    serializer_class = SimularDivisaoSerializer

    @extend_schema(request=SimularDivisaoSerializer, responses=RESPOSTA_GENERICA)
    def create(self, request):
        corpo = SimularDivisaoSerializer(
            data=request.data, context={"usuario": request.user}
        )
        if not corpo.is_valid():
            return _invalido(corpo.errors)
        dados = corpo.validated_data
        try:
            resultado = calcular_partes(
                dados["valor"],
                dados["divisao"],
                request.user,
                dados["amizades"],
                dados["partes"],
                dados["data"],
                dados["forma_pagamento"],
            )
        except ErroDivisao as erro:
            return resposta_erro(
                str(erro), status.HTTP_400_BAD_REQUEST, {erro.campo: [str(erro)]}
            )
        return resposta_ok(
            "Divisão calculada.",
            para_json(
                {
                    "sua_parte": resultado["sua_parte"],
                    "partes": [
                        {
                            "amigo": {
                                "id": p["amizade"].pk,
                                "nome": p["participante"].nome,
                            },
                            "valor": p["valor"],
                            "percentual": p["percentual"],
                        }
                        for p in resultado["partes"]
                    ],
                }
            ),
        )
