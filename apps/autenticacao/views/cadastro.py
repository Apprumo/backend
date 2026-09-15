import logging

from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication

from apps.autenticacao.helpers.tokens import tokens_para
from apps.autenticacao.serializers.cadastro import CadastroSerializer
from apps.autenticacao.serializers.cadastro_resposta import CadastroRespostaSerializer
from apps.autenticacao.serializers.usuario import UsuarioSerializer

logger = logging.getLogger(__name__)


class CadastroViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = CadastroSerializer
    permission_classes = [AllowAny]
    authentication_classes = (JWTAuthentication, SessionAuthentication)

    @extend_schema(
        request=CadastroSerializer,
        responses={201: CadastroRespostaSerializer, 400: None},
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Cadastro inválido. errors=%s", serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            usuario = serializer.save()
            usuario.criado_por = usuario
            usuario.save(update_fields=["criado_por"])

        corpo = UsuarioSerializer(usuario).data
        corpo.update(tokens_para(usuario))
        logger.info("Usuário cadastrado. id=%s", usuario.pk)
        return Response(corpo, status=status.HTTP_201_CREATED)
