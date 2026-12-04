from decimal import Decimal

from rest_framework import serializers

from apps.financeiro.serializers.campo_mes import CampoMes
from apps.objetivos.enums.tipos import SituacaoConfirmacao

CEM = Decimal("100")


class ObjetivoResumidoSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    nome = serializers.CharField()


class ItemSimulacaoSerializer(serializers.Serializer):
    objetivo = serializers.UUIDField()
    percentual = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal("0"),
        max_value=CEM,
    )


class SimulacaoSerializer(serializers.Serializer):
    """Body de `POST /objetivos/simular/`. Sem `renda`, a do mês atual."""

    renda = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        required=False,
        min_value=Decimal("0"),
    )
    itens = ItemSimulacaoSerializer(many=True)

    def validate_itens(self, itens):
        if sum((item["percentual"] for item in itens), Decimal("0")) > CEM:
            raise serializers.ValidationError("A soma das porcentagens passa de 100%.")
        ids = [item["objetivo"] for item in itens]
        if len(ids) != len(set(ids)):
            raise serializers.ValidationError("Há objetivos repetidos.")
        return itens


class LinhaSimulacaoSerializer(serializers.Serializer):
    objetivo = ObjetivoResumidoSerializer()
    percentual = serializers.DecimalField(max_digits=5, decimal_places=2)
    valor_mes = serializers.DecimalField(max_digits=14, decimal_places=2)
    termina_em = serializers.CharField(allow_null=True)
    no_prazo = serializers.BooleanField(allow_null=True)


class ResultadoSimulacaoSerializer(serializers.Serializer):
    renda = serializers.DecimalField(max_digits=14, decimal_places=2)
    sobra_do_mes = serializers.DecimalField(max_digits=16, decimal_places=2)
    total = serializers.DecimalField(max_digits=16, decimal_places=2)
    passa_da_sobra = serializers.BooleanField()
    itens = LinhaSimulacaoSerializer(many=True)


class ItemPlanoSerializer(serializers.Serializer):
    objetivo = serializers.UUIDField()
    valor_planejado = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=Decimal("0"),
    )


class PlanoSerializer(serializers.Serializer):
    """Body de `PATCH /objetivos/guardar-todo-mes/`: `itens` troca a lista inteira."""

    dia_lembrete = serializers.IntegerField(required=False, min_value=1, max_value=28)
    itens = ItemPlanoSerializer(many=True, required=False)

    def validate_itens(self, itens):
        ids = [item["objetivo"] for item in itens]
        if len(ids) != len(set(ids)):
            raise serializers.ValidationError("Há objetivos repetidos.")
        return itens


class ItemPlanoSaidaSerializer(serializers.Serializer):
    objetivo = ObjetivoResumidoSerializer()
    valor_planejado = serializers.DecimalField(max_digits=14, decimal_places=2)


class PlanoSaidaSerializer(serializers.Serializer):
    dia_lembrete = serializers.IntegerField()
    itens = ItemPlanoSaidaSerializer(many=True)


class ConfirmacaoSerializer(serializers.Serializer):
    """Body de `POST /objetivos/guardar-todo-mes/confirmacoes/`."""

    objetivo = serializers.UUIDField()
    mes = CampoMes()
    situacao = serializers.ChoiceField(
        choices=[
            SituacaoConfirmacao.CONFIRMADO,
            SituacaoConfirmacao.OUTRO_VALOR,
            SituacaoConfirmacao.NAO_ENVIADO,
        ]
    )
    valor_enviado = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        required=False,
        allow_null=True,
    )

    def validate(self, attrs):
        if attrs["situacao"] == SituacaoConfirmacao.OUTRO_VALOR:
            valor = attrs.get("valor_enviado")
            if valor is None or valor <= Decimal("0"):
                raise serializers.ValidationError(
                    {"valor_enviado": "Informe o valor que você enviou."}
                )
        return attrs


class LinhaConfirmacaoSerializer(serializers.Serializer):
    objetivo = ObjetivoResumidoSerializer()
    valor_planejado = serializers.DecimalField(max_digits=14, decimal_places=2)
    situacao = serializers.CharField()
    valor_enviado = serializers.DecimalField(
        max_digits=14, decimal_places=2, allow_null=True
    )


class ConfirmacoesDoMesSerializer(serializers.Serializer):
    mes = serializers.CharField()
    data_lembrete = serializers.DateField()
    confirmacoes = LinhaConfirmacaoSerializer(many=True)
