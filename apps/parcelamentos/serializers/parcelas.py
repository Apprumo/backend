from decimal import Decimal

from rest_framework import serializers

from apps.financeiro.enums.forma_pagamento import MAXIMO_PARCELAS, MINIMO_PARCELAS
from apps.financeiro.serializers.campo_mes import CampoMes
from apps.financeiro.serializers.despesas_do_mes import CartaoResumidoSerializer


def _dinheiro():
    return serializers.DecimalField(max_digits=16, decimal_places=2)


class ParcelaSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    numero = serializers.IntegerField()
    valor = _dinheiro()
    mes_fatura = CampoMes()
    vencimento = serializers.DateField()
    situacao = serializers.CharField()
    paga_em = serializers.DateField(allow_null=True)


class CompraParceladaSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    descricao = serializers.CharField()
    valor_total = _dinheiro()
    numero_parcelas = serializers.IntegerField()
    data = serializers.DateField()
    cartao = CartaoResumidoSerializer()


class ParcelasDaDespesaSerializer(serializers.Serializer):
    """Saída de `services.parcelas.detalhar_parcelas`. Somente leitura."""

    despesa = CompraParceladaSerializer()
    pagas = serializers.IntegerField()
    ja_pago = _dinheiro()
    falta_pagar = _dinheiro()
    parcelas = ParcelaSerializer(many=True)


class SimulacaoSerializer(serializers.Serializer):
    """Body de `POST /parcelamentos/simular/` (mostrar as parcelas antes de salvar)."""

    valor = serializers.DecimalField(max_digits=14, decimal_places=2)
    numero_parcelas = serializers.IntegerField(
        min_value=MINIMO_PARCELAS,
        max_value=MAXIMO_PARCELAS,
    )

    def validate_valor(self, valor):
        if valor <= Decimal("0"):
            raise serializers.ValidationError("O valor precisa ser maior que zero.")
        return valor


class ResultadoSimulacaoSerializer(serializers.Serializer):
    numero_parcelas = serializers.IntegerField()
    valor_parcela = _dinheiro()
    valor_ultima = _dinheiro()
    parcelas = serializers.ListField(child=_dinheiro())
