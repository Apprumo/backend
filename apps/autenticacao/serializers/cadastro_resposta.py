from rest_framework import serializers


class CadastroRespostaSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    nome = serializers.CharField()
    email = serializers.EmailField()
    criado_em = serializers.DateTimeField()
    access = serializers.CharField()
    refresh = serializers.CharField()
