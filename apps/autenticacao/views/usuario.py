import logging

from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.helpers.tokens import invalidar_tokens
from apps.autenticacao.serializers.mensagem import MensagemSerializer
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.autenticacao.serializers.usuario import UsuarioSerializer
from apps.comum.helpers.resposta import resposta_erro, resposta_ok

logger = logging.getLogger(__name__)


class UsuarioViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = UsuarioSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    parser_classes = (JSONParser, MultiPartParser, FormParser)

    @extend_schema(
        responses={200: UsuarioSerializer, 401: MensagemErroSerializer},
    )
    def retrieve(self, request, pk=None):
        logger.info("Consulta do usuário autenticado. id=%s", request.user.pk)
        dados = dict(self.get_serializer(request.user).data)
        return resposta_ok("Dados do usuário obtidos com sucesso.", dados)

    @extend_schema(
        request=UsuarioSerializer,
        responses={
            200: UsuarioSerializer,
            400: MensagemErroSerializer,
            401: MensagemErroSerializer,
        },
    )
    def partial_update(self, request):
        usuario = request.user
        serializer = self.get_serializer(usuario, data=request.data, partial=True)
        if not serializer.is_valid():
            logger.warning("Dados da conta recusados. campos=%s", list(serializer.errors))
            return resposta_erro(
                "Dados inválidos.", status.HTTP_400_BAD_REQUEST, serializer.errors
            )
        serializer.save(atualizado_por=usuario)
        logger.info("Dados da conta atualizados. id=%s", usuario.pk)
        return resposta_ok("Dados da conta atualizados.", dict(serializer.data))

    @extend_schema(
        request=None,
        responses={200: MensagemSerializer, 401: MensagemErroSerializer},
    )
    @action(detail=False, methods=["post"], url_path="excluir")
    def excluir(self, request):
        usuario = request.user
        with transaction.atomic():
            usuario.excluir_logicamente(por=usuario)
            invalidar_tokens(usuario)
        logger.info("Usuário excluído logicamente. id=%s", usuario.pk)
        return resposta_ok("Conta excluída com sucesso.")
