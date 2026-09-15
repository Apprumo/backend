from rest_framework import serializers


class RecuperacaoSerializer(serializers.Serializer):
    email = serializers.EmailField()
