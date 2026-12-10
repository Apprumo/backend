from decimal import Decimal
from uuid import UUID

from django.utils import timezone
from rest_framework import serializers

from apps.amigos.enums.tipos import FormaDivisao
from apps.amigos.helpers.amizades import amizades_aceitas
from apps.financeiro.enums.forma_pagamento import FormaPagamento


class ConviteSerializer(serializers.Serializer):
    email = serializers.EmailField(
        error_messages={"invalid": "Informe um e-mail válido."},
    )


class AcertoSerializer(serializers.Serializer):
    valor = serializers.DecimalField(max_digits=14, decimal_places=2)
    data = serializers.DateField(required=False)

    def validate_valor(self, valor):
        if valor <= Decimal("0"):
            raise serializers.ValidationError("O valor precisa ser maior que zero.")
        return valor

    def validate_data(self, valor):
        if valor > timezone.localdate():
            raise serializers.ValidationError("A data não pode ser no futuro.")
        return valor


class ReconhecerSerializer(serializers.Serializer):
    categoria = serializers.UUIDField(
        error_messages={"required": "Escolha a categoria da sua parte."},
    )


class CompartilhamentoSerializer(serializers.Serializer):
    """Divisão no body da despesa (§7.3). `amigos` e `partes` usam o id da amizade."""

    divisao = serializers.ChoiceField(choices=FormaDivisao.choices)
    amigos = serializers.ListField(child=serializers.UUIDField(), allow_empty=False)
    partes = serializers.DictField(
        child=serializers.DecimalField(max_digits=14, decimal_places=2),
        required=False,
    )

    def validate(self, attrs):
        usuario = self.context["usuario"]
        ids = list(dict.fromkeys(attrs["amigos"]))
        amizades = {a.pk: a for a in amizades_aceitas(usuario).filter(pk__in=ids)}
        if len(amizades) != len(ids):
            raise serializers.ValidationError(
                {"amigos": "Escolha só amigos que já aceitaram o convite."}
            )
        attrs["amizades"] = [amizades[i] for i in ids]
        partes = {}
        for chave, valor in (attrs.get("partes") or {}).items():
            try:
                partes[UUID(str(chave))] = valor
            except ValueError as erro:
                raise serializers.ValidationError(
                    {"partes": "Amigo inválido nas partes."}
                ) from erro
        attrs["partes"] = partes
        return attrs


class SimularDivisaoSerializer(CompartilhamentoSerializer):
    valor = serializers.DecimalField(max_digits=14, decimal_places=2)
    data = serializers.DateField()
    forma_pagamento = serializers.ChoiceField(
        choices=FormaPagamento.choices,
        required=False,
        default=FormaPagamento.A_VISTA,
    )

    def validate_valor(self, valor):
        if valor <= Decimal("0"):
            raise serializers.ValidationError("O valor precisa ser maior que zero.")
        return valor
