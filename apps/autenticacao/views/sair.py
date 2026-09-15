import logging

from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.autenticacao.serializers.sair import SairSerializer

logger = logging.getLogger(__name__)


class SairViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = SairSerializer
    permission_classes = [AllowAny]
    authentication_classes = (JWTAuthentication, SessionAuthentication)

    @extend_schema(
        request=SairSerializer,
        responses={204: None, 400: None, 401: None},
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Saída inválida. errors=%s", serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            token.blacklist()
        except TokenError:
            logger.warning("Saída com refresh inválido.")
            return Response(
                {"detail": "Refresh inválido ou expirado."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        logger.info("Saída concluída.")
        return Response(status=status.HTTP_204_NO_CONTENT)
