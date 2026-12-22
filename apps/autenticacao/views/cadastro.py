import logging

from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.helpers.limite import LimiteCadastroPorIp
from apps.autenticacao.helpers.tokens import tokens_para
from apps.autenticacao.serializers.cadastro import CadastroSerializer
from apps.autenticacao.serializers.cadastro_resposta import CadastroRespostaSerializer
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.autenticacao.serializers.usuario import UsuarioSerializer
from apps.comum.helpers.resposta import resposta_erro, resposta_ok

logger = logging.getLogger(__name__)


class CadastroViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = CadastroSerializer
    permission_classes = [AllowAny]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    # Por IP: evita criação automatizada em massa de contas (cadastro não tinha limite).
    throttle_classes = [LimiteCadastroPorIp]

    @extend_schema(
        request=CadastroSerializer,
        responses={
            201: CadastroRespostaSerializer,
            400: MensagemErroSerializer,
            429: MensagemErroSerializer,
        },
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Cadastro inválido. errors=%s", serializer.errors)
            return resposta_erro(
                "Dados inválidos.",
                status.HTTP_400_BAD_REQUEST,
                serializer.errors,
            )

        with transaction.atomic():
            usuario = serializer.save()
            usuario.criado_por = usuario
            usuario.save(update_fields=["criado_por"])

        dados = dict(UsuarioSerializer(usuario).data)
        dados.update(tokens_para(usuario))
        logger.info("Usuário cadastrado. id=%s", usuario.pk)
        return resposta_ok(
            "Cadastro realizado com sucesso.",
            dados,
            status=status.HTTP_201_CREATED,
        )
