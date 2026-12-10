from decimal import Decimal

from rest_framework import serializers

from apps.amigos.serializers.amigos import CompartilhamentoSerializer
from apps.cartoes.models import Cartao
from apps.contas.models import ContaBancaria
from apps.importacoes.models import TipoImportacao
from apps.importacoes.services.classificacao import (
    VIRA_CONTA,
    VIRA_FATURA,
    VIRA_PLANILHA,
)

CORRIGIVEIS_CONTA = ("despesa", "renda", "investimento", "ignorar")
CORRIGIVEIS_FATURA = ("compra", "estorno", "pagamento_fatura", "ignorar")
TODAS = {"conta": VIRA_CONTA, "fatura": VIRA_FATURA, "planilha": VIRA_PLANILHA}
CORRIGIVEIS = {
    "conta": CORRIGIVEIS_CONTA,
    "fatura": CORRIGIVEIS_FATURA,
    "planilha": VIRA_PLANILHA,
}


class EnvioSerializer(serializers.Serializer):
    """Etapa 1 (§13.2). Conta ou cartão do próprio usuário; a planilha não tem
    nenhum dos dois e o período, se não vier, é o das datas lidas."""

    tipo = serializers.ChoiceField(choices=TipoImportacao.choices)
    conta = serializers.UUIDField(required=False, allow_null=True)
    cartao = serializers.UUIDField(required=False, allow_null=True)
    periodo_inicio = serializers.DateField(required=False, allow_null=True)
    periodo_fim = serializers.DateField(required=False, allow_null=True)
    arquivo = serializers.FileField(
        error_messages={"required": "Envie o arquivo do extrato."},
    )

    def validate(self, attrs):
        usuario = self.context["usuario"]
        inicio, fim = attrs.get("periodo_inicio"), attrs.get("periodo_fim")
        if attrs["tipo"] != TipoImportacao.PLANILHA and (not inicio or not fim):
            raise serializers.ValidationError({"periodo_inicio": "Informe o período."})
        if inicio and fim and fim < inicio:
            raise serializers.ValidationError(
                {"periodo_fim": "O fim precisa ser depois do início."}
            )
        if attrs["tipo"] == TipoImportacao.PLANILHA:
            attrs["conta"], attrs["cartao"] = None, None
        elif attrs["tipo"] == TipoImportacao.CONTA:
            conta = ContaBancaria.objects.filter(
                usuario=usuario, pk=attrs.get("conta")
            ).first()
            if conta is None:
                raise serializers.ValidationError(
                    {"conta": "Escolha uma conta cadastrada em Contas bancárias."}
                )
            attrs["conta"], attrs["cartao"] = conta, None
        else:
            cartao = Cartao.objects.filter(
                usuario=usuario, pk=attrs.get("cartao")
            ).first()
            if cartao is None:
                raise serializers.ValidationError({"cartao": "Escolha um cartão."})
            attrs["cartao"], attrs["conta"] = cartao, None
        return attrs


class CorrecaoSerializer(serializers.Serializer):
    """Corrigir uma linha na revisão (§13.4). Só os campos enviados mudam."""

    data = serializers.DateField(required=False)
    descricao = serializers.CharField(max_length=120, required=False)
    valor = serializers.DecimalField(max_digits=14, decimal_places=2, required=False)
    vira = serializers.CharField(required=False)
    categoria = serializers.UUIDField(required=False, allow_null=True)
    categoria_nome = serializers.CharField(
        max_length=80, required=False, allow_null=True, allow_blank=True
    )
    investimento = serializers.UUIDField(required=False, allow_null=True)
    selecionada = serializers.BooleanField(required=False)
    compartilhamento = serializers.JSONField(required=False, allow_null=True)

    def validate_valor(self, valor):
        if valor <= Decimal("0"):
            raise serializers.ValidationError("O valor precisa ser maior que zero.")
        return valor

    def validate(self, attrs):
        importacao = self.context["importacao"]
        linha = self.context["linha"]
        if "vira" in attrs:
            base = CORRIGIVEIS[importacao.tipo]
            todas = TODAS[importacao.tipo]
            if attrs["vira"] not in todas or (
                attrs["vira"] not in base and attrs["vira"] != linha["vira"]
            ):
                raise serializers.ValidationError({"vira": "Opção inválida."})
        divisao = attrs.get("compartilhamento")
        if divisao:
            corpo = CompartilhamentoSerializer(
                data=divisao, context={"usuario": importacao.usuario}
            )
            if not corpo.is_valid():
                raise serializers.ValidationError({"compartilhamento": corpo.errors})
            attrs["compartilhamento"] = {
                "divisao": corpo.validated_data["divisao"],
                "amigos": [str(a.pk) for a in corpo.validated_data["amizades"]],
                "partes": {
                    str(k): str(v) for k, v in corpo.validated_data["partes"].items()
                },
            }
        return attrs


def aplicar_correcao(linha, dados):
    for campo in ("descricao", "vira", "selecionada", "compartilhamento"):
        if campo in dados:
            linha[campo] = dados[campo]
    if "categoria_nome" in dados:
        linha["categoria_nome"] = (dados["categoria_nome"] or "").strip() or None
    if dados.get("categoria"):
        linha["categoria_nome"] = None
    if "data" in dados:
        linha["data"] = dados["data"].isoformat()
    if "valor" in dados:
        linha["valor"] = str(dados["valor"])
    for campo in ("categoria", "investimento"):
        if campo in dados:
            linha[campo] = str(dados[campo]) if dados[campo] else None
    return linha
