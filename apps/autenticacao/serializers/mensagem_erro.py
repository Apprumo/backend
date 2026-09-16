from rest_framework import serializers


class MensagemErroSerializer(serializers.Serializer):
    mensagem = serializers.CharField()
    erros = serializers.DictField(required=False)
