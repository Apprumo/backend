from decimal import Decimal

from rest_framework import serializers

from apps.amigos.helpers.amizades import amizades_aceitas
from apps.emprestimos.models import Emprestimo
from apps.emprestimos.services.parcelas import (
    QUANTIDADE_MAXIMA,
    QUANTIDADE_MINIMA,
    gerar_parcelas,
)


class EmprestimoSerializer(serializers.ModelSerializer):
    quantidade_parcelas = serializers.IntegerField(
        write_only=True,
        required=False,
        min_value=QUANTIDADE_MINIMA,
        max_value=QUANTIDADE_MAXIMA,
    )

    class Meta:
        model = Emprestimo
        fields = [
            "id",
            "tipo",
            "amizade",
            "nome_contato",
            "valor_total",
            "data",
            "data_prevista_devolucao",
            "observacao",
            "quantidade_parcelas",
            "criado_em",
        ]
        read_only_fields = ["id", "criado_em"]

    def validate_valor_total(self, valor):
        if valor <= Decimal("0"):
            raise serializers.ValidationError("O valor precisa ser maior que zero.")
        return valor

    def validate(self, attrs):
        instancia = self.instance
        amizade = attrs.get("amizade", getattr(instancia, "amizade", None))
        nome_contato = attrs.get(
            "nome_contato", getattr(instancia, "nome_contato", "")
        )
        if amizade is None and not (nome_contato or "").strip():
            raise serializers.ValidationError(
                {"nome_contato": "Escolha um amigo ou informe um nome."}
            )
        if amizade is not None:
            usuario = self.context["usuario"]
            if not amizades_aceitas(usuario).filter(pk=amizade.pk).exists():
                raise serializers.ValidationError(
                    {"amizade": "Escolha um amigo que já aceitou o convite."}
                )
        return attrs

    def create(self, validated_data):
        quantidade_parcelas = validated_data.pop("quantidade_parcelas", None)
        emprestimo = Emprestimo.objects.create(**validated_data)
        if quantidade_parcelas:
            gerar_parcelas(
                emprestimo, quantidade_parcelas, por=validated_data.get("criado_por")
            )
        return emprestimo

    def update(self, instance, validated_data):
        validated_data.pop("quantidade_parcelas", None)
        return super().update(instance, validated_data)
