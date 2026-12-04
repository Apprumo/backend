from rest_framework import serializers


class MensagemFinanceiroSerializer(serializers.Serializer):
    """Respostas que só trazem `mensagem` (exclusão lógica)."""

    mensagem = serializers.CharField()
