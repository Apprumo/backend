from decimal import Decimal

from rest_framework import serializers

from apps.financeiro.models import Renda
from apps.financeiro.serializers.campo_mes import CampoMes


class RendaSerializer(serializers.ModelSerializer):
    mes_referencia = CampoMes()
    encerrada_em = CampoMes(read_only=True)

    class Meta:
        model = Renda
        fields = [
            "id",
            "descricao",
            "valor",
            "tipo",
            "no_vale",
            "mes_referencia",
            "encerrada_em",
            "criado_em",
        ]
        read_only_fields = ["id", "criado_em"]

    def validate_descricao(self, valor):
        descricao = " ".join(valor.split())
        if not descricao:
            raise serializers.ValidationError("Informe a descrição.")
        return descricao

    def validate_valor(self, valor):
        if valor <= Decimal("0"):
            raise serializers.ValidationError("O valor precisa ser maior que zero.")
        return valor
