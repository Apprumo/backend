from rest_framework import serializers

from apps.financeiro.serializers.campo_mes import CampoMes


class CategoriaResumidaSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    nome = serializers.CharField()


class DespesaDoMesSerializer(serializers.Serializer):
    """Uma despesa num mês (`services.despesas_do_mes.OcorrenciaDespesa`)."""

    id = serializers.UUIDField(source="despesa.id")
    descricao = serializers.CharField(source="despesa.descricao")
    observacao = serializers.CharField(source="despesa.observacao")
    valor = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        source="despesa.valor",
    )
    categoria = CategoriaResumidaSerializer(source="despesa.categoria")
    forma_pagamento = serializers.CharField(source="despesa.forma_pagamento")
    repeticao = serializers.CharField(source="despesa.repeticao")
    data = serializers.DateField(source="despesa.data")
    data_no_mes = serializers.DateField()
    situacao = serializers.CharField()
    encerrada_em = CampoMes(source="despesa.encerrada_em")
