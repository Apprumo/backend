from rest_framework import serializers

from apps.autenticacao.models import Usuario


class UsuarioSerializer(serializers.ModelSerializer):
    """GET: dados da conta. PATCH (parcial): nome, email e foto (J30)."""

    remover_foto = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = Usuario
        fields = [
            "id",
            "nome",
            "email",
            "foto",
            "remover_foto",
            "criado_em",
        ]
        read_only_fields = ["id", "criado_em"]
        extra_kwargs = {
            "nome": {"required": False},
            "email": {"required": False},
            "foto": {"required": False},
        }

    def update(self, instance, validated_data):
        remover = validated_data.pop("remover_foto", False)
        se_envia_foto = "foto" in validated_data
        if remover and not se_envia_foto and instance.foto:
            instance.foto.delete(save=False)
            instance.foto = None
        return super().update(instance, validated_data)
