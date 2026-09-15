from rest_framework import serializers


class ConfirmacaoRecuperacaoSerializer(serializers.Serializer):
    token = serializers.CharField()
    nova_senha = serializers.CharField(write_only=True, min_length=8)
