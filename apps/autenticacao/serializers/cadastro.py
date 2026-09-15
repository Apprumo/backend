from rest_framework import serializers

from apps.autenticacao.models import Usuario


class CadastroSerializer(serializers.ModelSerializer):
    senha = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = Usuario
        fields = [
            "nome",
            "email",
            "senha",
        ]

    def create(self, dados_validados):
        senha = dados_validados.pop("senha")
        return Usuario.objects.create_user(password=senha, **dados_validados)
