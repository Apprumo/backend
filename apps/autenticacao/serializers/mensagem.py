from rest_framework import serializers


class MensagemSerializer(serializers.Serializer):
    mensagem = serializers.CharField()
