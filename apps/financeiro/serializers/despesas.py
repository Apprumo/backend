from decimal import Decimal

from rest_framework import serializers

from apps.financeiro.enums.forma_pagamento import FormaPagamento
from apps.financeiro.models import Categoria, Despesa
from apps.financeiro.serializers.campo_mes import CampoMes


class DespesaSerializer(serializers.ModelSerializer):
    """Criar, editar e detalhar. `categoria` só aceita as do próprio usuário."""

    categoria = serializers.PrimaryKeyRelatedField(
        queryset=Categoria.objects.none(),
        error_messages={
            "does_not_exist": "Categoria não encontrada.",
            "required": "Escolha uma categoria.",
        },
    )
    forma_pagamento = serializers.ChoiceField(
        choices=FormaPagamento.choices,
        error_messages={
            "invalid_choice": (
                "Forma de pagamento indisponível. No cartão e parcelado chegam "
                "com os cartões."
            ),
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

    def validate_descricao(self, valor):
        descricao = " ".join(valor.split())
        if not descricao:
            raise serializers.ValidationError("Informe a descrição.")
        return descricao

    def validate_valor(self, valor):
        if valor <= Decimal("0"):
            raise serializers.ValidationError("O valor precisa ser maior que zero.")
        return valor
