from rest_framework import serializers

from apps.financeiro.serializers.despesas_do_mes import CategoriaResumidaSerializer


def _dinheiro():
    return serializers.DecimalField(max_digits=16, decimal_places=2)


class GastoCategoriaSerializer(serializers.Serializer):
    categoria = CategoriaResumidaSerializer()
    total = _dinheiro()
    percentual = serializers.DecimalField(max_digits=5, decimal_places=1)


class ProximaAPagarSerializer(serializers.Serializer):
    tipo = serializers.CharField(
        help_text="despesa, fatura (id do cartão) ou amigo (id da participação)"
    )
    id = serializers.UUIDField()
    descricao = serializers.CharField()
    valor = _dinheiro()
    data_no_mes = serializers.DateField()
    situacao = serializers.CharField()


class ValeSerializer(serializers.Serializer):
    """Vale alimentação/refeição do mês: saldo à parte do da conta."""

    rendas = _dinheiro()
    despesas = _dinheiro()
    saldo = _dinheiro()


class ResumoMesSerializer(serializers.Serializer):
    """Saída de `services.resumo_mes.calcular_resumo`. Somente leitura."""

    mes = serializers.CharField()
    total_rendas = _dinheiro()
    total_despesas = _dinheiro()
    despesas_pagas = _dinheiro()
    despesas_a_pagar = _dinheiro()
    despesas_atrasadas = _dinheiro()
    guardado_no_mes = _dinheiro()
    investido_no_mes = _dinheiro()
    saldo_atual = _dinheiro()
    saldo_previsto = _dinheiro()
    comprometido = _dinheiro()
    quantidade_despesas = serializers.IntegerField()
    quantidade_rendas = serializers.IntegerField()
    vale = ValeSerializer()
    gastos_por_categoria = GastoCategoriaSerializer(many=True)
    proximas_a_pagar = ProximaAPagarSerializer(many=True)
