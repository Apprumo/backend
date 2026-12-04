from rest_framework import serializers

from apps.financeiro.models import Categoria


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ["id", "nome", "criado_em"]
        read_only_fields = ["id", "criado_em"]

    def validate_nome(self, valor):
        nome = " ".join(valor.split())
        if not nome:
            raise serializers.ValidationError("Informe o nome da categoria.")
        existentes = Categoria.objects.filter(
            usuario=self.context["request"].user,
            nome__iexact=nome,
        )
        if self.instance is not None:
            existentes = existentes.exclude(pk=self.instance.pk)
        if existentes.exists():
            raise serializers.ValidationError(
                "Você já tem uma categoria com esse nome."
            )
        return nome
