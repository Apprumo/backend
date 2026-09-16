from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as ErroValidacaoDjango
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

    def validate_senha(self, senha):
        usuario = Usuario(
            email=self.initial_data.get("email", ""),
            nome=self.initial_data.get("nome", ""),
        )
        try:
            validate_password(senha, user=usuario)
        except ErroValidacaoDjango as erro:
            raise serializers.ValidationError(list(erro.messages)) from erro
        return senha

    def create(self, dados_validados):
        senha = dados_validados.pop("senha")
        return Usuario.objects.create_user(password=senha, **dados_validados)
