import logging

from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication

from apps.autenticacao.helpers.tokens import invalidar_tokens
from apps.autenticacao.serializers.usuario import UsuarioSerializer

logger = logging.getLogger(__name__)


class UsuarioViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = UsuarioSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (JWTAuthentication, SessionAuthentication)

    @extend_schema(responses={200: UsuarioSerializer, 401: None})
    def retrieve(self, request, pk=None):
        logger.info("Consulta do usuário autenticado. id=%s", request.user.pk)
        return Response(self.get_serializer(request.user).data)

    @extend_schema(request=None, responses={204: None, 401: None})
    @action(detail=False, methods=["post"], url_path="excluir")
    def excluir(self, request):
        usuario = request.user
        with transaction.atomic():
            usuario.excluir_logicamente(por=usuario)
            invalidar_tokens(usuario)
        logger.info("Usuário excluído logicamente. id=%s", usuario.pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
