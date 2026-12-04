import re
from decimal import Decimal

from rest_framework import serializers

from apps.cartoes.models import Cartao

_FINAL = re.compile(r"^\d{4}$")


class CartaoSerializer(serializers.ModelSerializer):
    """Criar e editar cartão. Nunca recebe número completo, validade nem código."""

    final = serializers.CharField(
        max_length=4,
        allow_null=True,
        allow_blank=True,
        required=False,
    )

    class Meta:
        model = Cartao
        fields = [
            "id",
            "nome",
            "final",
            "limite",
            "dia_fechamento",
            "dia_vencimento",
            "criado_em",
        ]
        read_only_fields = ["id", "criado_em"]

    def validate_nome(self, valor):
        nome = " ".join(valor.split())
        if not nome:
            raise serializers.ValidationError("Informe o nome do cartão.")
        return nome

    def validate_final(self, valor):
        if not valor:
            return None
        if not _FINAL.match(valor):
            raise serializers.ValidationError("Informe só os 4 últimos dígitos.")
        return valor

    def validate_limite(self, valor):
        if valor < Decimal("0"):
            raise serializers.ValidationError("O limite não pode ser negativo.")
        return valor

    def _dia(self, valor):
        if not 1 <= valor <= 31:
            raise serializers.ValidationError("Use um dia de 1 a 31.")
        return valor

    def validate_dia_fechamento(self, valor):
        return self._dia(valor)

    def validate_dia_vencimento(self, valor):
        return self._dia(valor)
