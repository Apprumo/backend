import logging

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.comum.helpers.resposta import resposta_erro, resposta_ok
from apps.financeiro.helpers.rotas import UUID_REGEX
from apps.notificacoes.models import Notificacao
from apps.notificacoes.serializers.notificacao import NotificacaoSerializer

logger = logging.getLogger(__name__)

LIMITE_LISTA = 30
MENSAGEM_NAO_ENCONTRADA = "Notificação não encontrada."


class NotificacoesViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """Sino do topo: últimas notificações e quantas estão sem ler (J31)."""

    serializer_class = NotificacaoSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    lookup_value_regex = UUID_REGEX

    def _minhas(self, request):
        return Notificacao.objects.filter(usuario=request.user)

    @extend_schema(responses={200: serializers.DictField()})
    def list(self, request):
        notificacoes = self._minhas(request)[:LIMITE_LISTA]
        nao_lidas = self._minhas(request).filter(lida=False).count()
        return resposta_ok(
            "Notificações obtidas com sucesso.",
            {
                "notificacoes": self.get_serializer(notificacoes, many=True).data,
                "nao_lidas": nao_lidas,
            },
        )

    @extend_schema(
        request=None,
        responses={200: serializers.DictField(), 404: MensagemErroSerializer},
    )
    @action(detail=True, methods=["post"], url_path="ler")
    def ler(self, request, pk=None):
        notificacao = self._minhas(request).filter(pk=pk).first()
        if notificacao is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADA, status.HTTP_404_NOT_FOUND)
        if not notificacao.lida:
            notificacao.lida = True
            notificacao.lida_em = timezone.now()
            notificacao.atualizado_por = request.user
            notificacao.save(update_fields=["lida", "lida_em"])
        return resposta_ok("Notificação marcada como lida.")

    @extend_schema(request=None, responses={200: serializers.DictField()})
    @action(detail=False, methods=["post"], url_path="ler-todas")
    def ler_todas(self, request):
        agora = timezone.now()
        self._minhas(request).filter(lida=False).update(lida=True, lida_em=agora)
        logger.info("Notificações marcadas como lidas. usuario=%s", request.user.pk)
        return resposta_ok("Notificações marcadas como lidas.")
