from rest_framework import serializers

from apps.autenticacao.models import Usuario


class UsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        fields = [
            "id",
            "nome",
            "email",
            "criado_em",
        ]
        read_only_fields = [
            "id",
            "nome",
            "email",
            "criado_em",
        ]
