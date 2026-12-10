from rest_framework import serializers

from apps.contas.models import ContaBancaria


class ContaBancariaSerializer(serializers.ModelSerializer):
    apelido = serializers.CharField(max_length=60)

    class Meta:
        model = ContaBancaria
        fields = ["id", "banco", "tipo", "apelido", "criado_em"]
        read_only_fields = ["id", "criado_em"]

    def validate_apelido(self, valor):
        apelido = " ".join(valor.split())
        if not apelido:
            raise serializers.ValidationError("Informe um apelido para a conta.")
        return apelido
