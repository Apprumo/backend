from rest_framework import serializers

from apps.autenticacao.helpers.painel import (
    validar_grafico_carteira,
    validar_quadros,
    validar_resumo,
)
from apps.autenticacao.models import PreferenciaPainel


class PreferenciaPainelSerializer(serializers.ModelSerializer):
    quadros = serializers.JSONField(required=False)
    resumo = serializers.JSONField(required=False)
    grafico_carteira = serializers.JSONField(required=False)

    class Meta:
        model = PreferenciaPainel
        fields = ["quadros", "resumo", "grafico_carteira", "atualizado_em"]
        read_only_fields = ["atualizado_em"]

    @staticmethod
    def _validar(funcao, valor):
        try:
            return funcao(valor)
        except ValueError as erro:
            raise serializers.ValidationError(str(erro)) from erro

    def validate_quadros(self, valor):
        return self._validar(validar_quadros, valor)

    def validate_resumo(self, valor):
        return self._validar(validar_resumo, valor)

    def validate_grafico_carteira(self, valor):
        return self._validar(validar_grafico_carteira, valor)
