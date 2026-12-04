from decimal import Decimal

from rest_framework import serializers

from apps.cartoes.models import Cartao
from apps.financeiro.enums.forma_pagamento import (
    FORMAS_NO_CARTAO,
    MAXIMO_PARCELAS,
    MINIMO_PARCELAS,
    FormaPagamento,
)
from apps.financeiro.enums.repeticao import Repeticao
from apps.financeiro.models import Categoria, Despesa
from apps.financeiro.serializers.campo_mes import CampoMes


class DespesaSerializer(serializers.ModelSerializer):
    """Criar, editar e detalhar. Categoria e cartão só do próprio usuário."""

    categoria = serializers.PrimaryKeyRelatedField(
        queryset=Categoria.objects.none(),
        error_messages={
            "does_not_exist": "Categoria não encontrada.",
            "required": "Escolha uma categoria.",
        },
    )
    cartao = serializers.PrimaryKeyRelatedField(
        queryset=Cartao.objects.none(),
        allow_null=True,
        required=False,
        error_messages={"does_not_exist": "Cartão não encontrado."},
    )
    forma_pagamento = serializers.ChoiceField(choices=FormaPagamento.choices)
    numero_parcelas = serializers.IntegerField(
        allow_null=True,
        required=False,
        min_value=MINIMO_PARCELAS,
        max_value=MAXIMO_PARCELAS,
        error_messages={
            "min_value": f"Use de {MINIMO_PARCELAS} a {MAXIMO_PARCELAS} parcelas.",
            "max_value": f"Use de {MINIMO_PARCELAS} a {MAXIMO_PARCELAS} parcelas.",
        },
    )
    observacao = serializers.CharField(
        max_length=500,
        allow_blank=True,
        required=False,
        trim_whitespace=True,
    )
    encerrada_em = CampoMes(read_only=True)

    class Meta:
        model = Despesa
        fields = [
            "id",
            "descricao",
            "observacao",
            "valor",
            "categoria",
            "forma_pagamento",
            "repeticao",
            "data",
            "cartao",
            "numero_parcelas",
            "encerrada_em",
            "criado_em",
        ]
        read_only_fields = ["id", "criado_em"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request is not None and request.user.is_authenticated:
            self.fields["categoria"].queryset = Categoria.objects.filter(
                usuario=request.user
            )
            self.fields["cartao"].queryset = Cartao.objects.filter(usuario=request.user)

    def validate_descricao(self, valor):
        descricao = " ".join(valor.split())
        if not descricao:
            raise serializers.ValidationError("Informe a descrição.")
        return descricao

    def validate_valor(self, valor):
        if valor <= Decimal("0"):
            raise serializers.ValidationError("O valor precisa ser maior que zero.")
        return valor

    def _atual(self, attrs, campo):
        if campo in attrs:
            return attrs[campo]
        return getattr(self.instance, campo, None) if self.instance else None

    def validate(self, attrs):
        forma = self._atual(attrs, "forma_pagamento")
        cartao = self._atual(attrs, "cartao")
        parcelas = self._atual(attrs, "numero_parcelas")
        repeticao = self._atual(attrs, "repeticao") or Repeticao.VARIAVEL
        if forma in FORMAS_NO_CARTAO:
            if cartao is None:
                raise serializers.ValidationError({"cartao": "Escolha o cartão."})
        else:
            # Fora do cartão, cartão e parcelas não se aplicam.
            attrs["cartao"] = None
            attrs["numero_parcelas"] = None
        if forma == FormaPagamento.PARCELADO:
            if parcelas is None:
                raise serializers.ValidationError(
                    {"numero_parcelas": "Informe o número de parcelas (2 a 48)."}
                )
            if repeticao == Repeticao.FIXA:
                raise serializers.ValidationError(
                    {"repeticao": "Compra parcelada não pode ser fixa."}
                )
        elif forma == FormaPagamento.CARTAO:
            attrs["numero_parcelas"] = None
        return attrs
