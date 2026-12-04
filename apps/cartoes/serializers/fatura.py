from rest_framework import serializers

from apps.financeiro.serializers.despesas_do_mes import CategoriaResumidaSerializer


def _dinheiro():
    return serializers.DecimalField(max_digits=16, decimal_places=2)


class ParcelaResumidaSerializer(serializers.Serializer):
    numero = serializers.IntegerField()
    total = serializers.IntegerField()


class LancamentoFaturaSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    descricao = serializers.CharField()
    observacao = serializers.CharField()
    categoria = CategoriaResumidaSerializer()
    data = serializers.DateField()
    valor = _dinheiro()
    tipo = serializers.CharField()
    parcela = ParcelaResumidaSerializer(allow_null=True)


class FaturaSerializer(serializers.Serializer):
    """Saída de `services.fatura.montar_fatura`. Somente leitura."""

    mes = serializers.CharField()
    periodo_inicio = serializers.DateField()
    data_fechamento = serializers.DateField()
    data_vencimento = serializers.DateField()
    situacao = serializers.CharField()
    total = _dinheiro()
    sua_parte = _dinheiro()
    de_amigos = _dinheiro()
    lancamentos = LancamentoFaturaSerializer(many=True)


class FaturaAtualSerializer(serializers.Serializer):
    mes = serializers.CharField()
    total = _dinheiro()
    situacao = serializers.CharField()
    data_vencimento = serializers.DateField()


class ResumoCartaoSerializer(serializers.Serializer):
    """Campos calculados do cartão (`services.fatura.resumo_do_cartao`)."""

    comprometido = _dinheiro()
    limite_disponivel = _dinheiro()
    fatura_atual = FaturaAtualSerializer()
