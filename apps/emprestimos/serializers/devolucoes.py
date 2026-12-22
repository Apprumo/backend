from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers


class DevolucaoSerializer(serializers.Serializer):
    valor = serializers.DecimalField(max_digits=14, decimal_places=2)
    data = serializers.DateField(required=False)

    def validate_valor(self, valor):
        if valor <= Decimal("0"):
            raise serializers.ValidationError("O valor precisa ser maior que zero.")
        return valor

    def validate_data(self, valor):
        if valor > timezone.localdate():
            raise serializers.ValidationError("A data não pode ser no futuro.")
        return valor
