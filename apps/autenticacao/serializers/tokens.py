from rest_framework import serializers


class TokensSerializer(serializers.Serializer):
    mensagem = serializers.CharField()
    access = serializers.CharField()
    refresh = serializers.CharField()
