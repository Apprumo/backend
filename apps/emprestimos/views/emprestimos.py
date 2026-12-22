import logging

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.autenticacao.helpers.autenticacao import AutenticacaoJWT
from apps.autenticacao.serializers.mensagem_erro import MensagemErroSerializer
from apps.comum.helpers.para_json import para_json
from apps.comum.helpers.resposta import resposta_erro, resposta_ok
from apps.emprestimos.helpers.emprestimos import buscar_emprestimo, detalhar
from apps.emprestimos.models import Emprestimo
from apps.emprestimos.serializers.devolucoes import DevolucaoSerializer
from apps.emprestimos.serializers.emprestimos import EmprestimoSerializer
from apps.emprestimos.services.devolucoes import ErroDevolucao, registrar_devolucao
from apps.emprestimos.services.resumo import resumo
from apps.financeiro.helpers.rotas import UUID_REGEX
from apps.financeiro.serializers.mensagem import MensagemFinanceiroSerializer

logger = logging.getLogger(__name__)

MENSAGEM_NAO_ENCONTRADO = "Empréstimo não encontrado."


class EmprestimoViewSet(viewsets.ViewSet, generics.GenericAPIView):
    """Empréstimos concedidos a alguém ou tomados de alguém."""

    serializer_class = EmprestimoSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (AutenticacaoJWT, SessionAuthentication)
    lookup_value_regex = UUID_REGEX

    def get_serializer_context(self):
        contexto = super().get_serializer_context()
        contexto["usuario"] = self.request.user
        return contexto

    @extend_schema(responses={200: serializers.DictField()})
    def list(self, request):
        emprestimos = (
            Emprestimo.objects.filter(usuario=request.user)
            .select_related("amizade", "amizade__solicitante", "amizade__convidado")
            .prefetch_related("parcelas", "devolucoes")
        )
        dados = [detalhar(e) for e in emprestimos]
        logger.info("Empréstimos listados. usuario=%s", request.user.pk)
        return resposta_ok("Empréstimos obtidos com sucesso.", {"emprestimos": dados})

    @extend_schema(responses={200: serializers.DictField()})
    @action(detail=False, methods=["get"], url_path="resumo")
    def visao_consolidada(self, request):
        dados = para_json(resumo(request.user))
        return resposta_ok("Resumo obtido com sucesso.", dados)

    @extend_schema(
        request=EmprestimoSerializer,
        responses={201: serializers.DictField(), 400: MensagemErroSerializer},
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("Empréstimo recusado. campos=%s", list(serializer.errors))
            return resposta_erro(
                "Dados inválidos.", status.HTTP_400_BAD_REQUEST, serializer.errors
            )
        emprestimo = serializer.save(usuario=request.user, criado_por=request.user)
        logger.info("Empréstimo criado. id=%s", emprestimo.pk)
        return resposta_ok(
            "Empréstimo cadastrado.",
            detalhar(emprestimo),
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(
        responses={200: serializers.DictField(), 404: MensagemErroSerializer}
    )
    def retrieve(self, request, pk=None):
        emprestimo = buscar_emprestimo(request.user, pk)
        if emprestimo is None:
            logger.warning("Empréstimo não encontrado. id=%s", pk)
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        return resposta_ok("Empréstimo obtido com sucesso.", detalhar(emprestimo))

    @extend_schema(
        request=EmprestimoSerializer,
        responses={
            200: serializers.DictField(),
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    def partial_update(self, request, pk=None):
        emprestimo = buscar_emprestimo(request.user, pk)
        if emprestimo is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(emprestimo, data=request.data, partial=True)
        if not serializer.is_valid():
            return resposta_erro(
                "Dados inválidos.", status.HTTP_400_BAD_REQUEST, serializer.errors
            )
        serializer.save(atualizado_por=request.user)
        logger.info("Empréstimo editado. id=%s", emprestimo.pk)
        return resposta_ok("Empréstimo atualizado.", detalhar(emprestimo))

    @extend_schema(
        responses={200: MensagemFinanceiroSerializer, 404: MensagemErroSerializer}
    )
    def destroy(self, request, pk=None):
        emprestimo = buscar_emprestimo(request.user, pk)
        if emprestimo is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        emprestimo.excluir_logicamente(por=request.user)
        logger.info("Empréstimo excluído logicamente. id=%s", emprestimo.pk)
        return resposta_ok(
            "Empréstimo excluído. Ele some das listas e dos cálculos."
        )

    @extend_schema(
        request=DevolucaoSerializer,
        responses={
            200: serializers.DictField(),
            400: MensagemErroSerializer,
            404: MensagemErroSerializer,
        },
    )
    @action(detail=True, methods=["post"], url_path="devolucoes")
    def devolver(self, request, pk=None):
        emprestimo = buscar_emprestimo(request.user, pk)
        if emprestimo is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        corpo = DevolucaoSerializer(data=request.data)
        if not corpo.is_valid():
            return resposta_erro(
                "Dados inválidos.", status.HTTP_400_BAD_REQUEST, corpo.errors
            )
        try:
            registrar_devolucao(
                emprestimo,
                corpo.validated_data["valor"],
                corpo.validated_data.get("data") or timezone.localdate(),
                por=request.user,
            )
        except ErroDevolucao as erro:
            return resposta_erro(
                str(erro), status.HTTP_400_BAD_REQUEST, {"valor": [str(erro)]}
            )
        logger.info("Devolução registrada. emprestimo=%s", emprestimo.pk)
        return resposta_ok("Devolução registrada.", detalhar(emprestimo))

    @extend_schema(
        request=None,
        responses={200: serializers.DictField(), 404: MensagemErroSerializer},
    )
    @action(detail=True, methods=["post"], url_path="finalizar")
    def finalizar(self, request, pk=None):
        emprestimo = buscar_emprestimo(request.user, pk)
        if emprestimo is None:
            return resposta_erro(MENSAGEM_NAO_ENCONTRADO, status.HTTP_404_NOT_FOUND)
        emprestimo.finalizado = True
        emprestimo.finalizado_em = timezone.now()
        emprestimo.atualizado_por = request.user
        emprestimo.save()
        logger.info("Empréstimo finalizado. id=%s", emprestimo.pk)
        return resposta_ok(
            "Empréstimo finalizado. Sai dos cálculos, mas o histórico continua.",
            detalhar(emprestimo),
        )
