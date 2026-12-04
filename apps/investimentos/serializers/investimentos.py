from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from apps.investimentos.models import Investimento

CAMPOS_DE_POSICAO = ("valor_aplicado", "valor_atual")


def _positivo(valor, mensagem="O valor precisa ser maior que zero."):
    if valor <= Decimal("0"):
        raise serializers.ValidationError(mensagem)
    return valor


def _sem_futuro(data):
    if data is not None and data > timezone.localdate():
        raise serializers.ValidationError("A data não pode ser no futuro.")
    return data


class InvestimentoSerializer(serializers.ModelSerializer):
    """Cadastro e edição do ativo (§12.2).

    Na edição, aplicado e atual não mudam: use aporte, resgate ou atualização de
    valor, que ficam no histórico. `tira_do_saldo` só vale no cadastro (§12.6).
    """

    nome = serializers.CharField(max_length=80)
    instituicao = serializers.CharField(max_length=80)
    observacao = serializers.CharField(max_length=500, required=False, allow_blank=True)
    quantidade = serializers.DecimalField(
        max_digits=18,
        decimal_places=8,
        required=False,
        allow_null=True,
    )
    tira_do_saldo = serializers.BooleanField(required=False, default=True)

    class Meta:
        model = Investimento
        fields = [
            "nome",
            "tipo",
            "instituicao",
            "valor_aplicado",
            "valor_atual",
            "quantidade",
            "data_aplicacao_inicial",
            "observacao",
            "tira_do_saldo",
        ]

    def validate_nome(self, valor):
        nome = " ".join(valor.split())
        if not nome:
            raise serializers.ValidationError("Informe o nome do ativo.")
        return nome

    def validate_instituicao(self, valor):
        instituicao = " ".join(valor.split())
        if not instituicao:
            raise serializers.ValidationError("Informe a corretora ou o banco.")
        return instituicao

    def validate_valor_aplicado(self, valor):
        return _positivo(valor, "O valor aplicado precisa ser maior que zero.")

    def validate_valor_atual(self, valor):
        if valor < Decimal("0"):
            raise serializers.ValidationError("O valor atual não pode ser negativo.")
        return valor

    def validate_quantidade(self, valor):
        if valor is not None and valor <= Decimal("0"):
            raise serializers.ValidationError(
                "A quantidade precisa ser maior que zero."
            )
        return valor

    def validate_data_aplicacao_inicial(self, valor):
        return _sem_futuro(valor)

    def validate(self, attrs):
        if self.instance is not None:
            proibidos = [c for c in CAMPOS_DE_POSICAO if c in self.initial_data]
            if proibidos:
                raise serializers.ValidationError(
                    {
                        campo: (
                            "Para mudar a posição, use aporte, resgate ou "
                            "atualização de valor."
                        )
                        for campo in proibidos
                    }
                )
            attrs.pop("tira_do_saldo", None)
            return attrs
        for campo in CAMPOS_DE_POSICAO:
            if campo not in attrs:
                raise serializers.ValidationError({campo: "Informe o valor."})
        return attrs


class InvestimentoDetalheSerializer(serializers.Serializer):
    """Saída de `services.carteira.detalhar`. Somente leitura."""

    id = serializers.UUIDField()
    nome = serializers.CharField()
    tipo = serializers.CharField()
    instituicao = serializers.CharField()
    valor_aplicado = serializers.DecimalField(max_digits=16, decimal_places=2)
    valor_atual = serializers.DecimalField(max_digits=16, decimal_places=2)
    resultado = serializers.DecimalField(max_digits=16, decimal_places=2)
    rentabilidade = serializers.DecimalField(max_digits=12, decimal_places=2)
    quantidade = serializers.DecimalField(
        max_digits=18,
        decimal_places=8,
        allow_null=True,
        normalize_output=True,
    )
    data_aplicacao_inicial = serializers.DateField(allow_null=True)
    observacao = serializers.CharField()
    status = serializers.CharField()
    criado_em = serializers.DateTimeField()


class MovimentacaoInvestimentoSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    tipo = serializers.CharField()
    valor = serializers.DecimalField(max_digits=14, decimal_places=2)
    data = serializers.DateField()
    tira_do_saldo = serializers.BooleanField()


class AporteSerializer(serializers.Serializer):
    valor = serializers.DecimalField(max_digits=14, decimal_places=2)
    data = serializers.DateField(required=False)
    tira_do_saldo = serializers.BooleanField(required=False, default=True)

    def validate_valor(self, valor):
        return _positivo(valor)

    def validate_data(self, valor):
        return _sem_futuro(valor)


class ResgateSerializer(serializers.Serializer):
    valor = serializers.DecimalField(max_digits=14, decimal_places=2)
    data = serializers.DateField(required=False)

    def validate_valor(self, valor):
        return _positivo(valor)

    def validate_data(self, valor):
        return _sem_futuro(valor)


class AtualizacaoSerializer(serializers.Serializer):
    valor_atual = serializers.DecimalField(max_digits=14, decimal_places=2)
    data = serializers.DateField(required=False)

    def validate_valor_atual(self, valor):
        if valor < Decimal("0"):
            raise serializers.ValidationError("O valor atual não pode ser negativo.")
        return valor

    def validate_data(self, valor):
        return _sem_futuro(valor)


class FatiaSerializer(serializers.Serializer):
    chave = serializers.CharField()
    nome = serializers.CharField()
    valor = serializers.DecimalField(max_digits=16, decimal_places=2)
    percentual = serializers.DecimalField(max_digits=6, decimal_places=2)


class DistribuicaoSerializer(serializers.Serializer):
    tipo = FatiaSerializer(many=True)
    ativo = FatiaSerializer(many=True)
    instituicao = FatiaSerializer(many=True)


class TotaisCarteiraSerializer(serializers.Serializer):
    aplicado = serializers.DecimalField(max_digits=16, decimal_places=2)
    atual = serializers.DecimalField(max_digits=16, decimal_places=2)
    resultado = serializers.DecimalField(max_digits=16, decimal_places=2)
    rentabilidade = serializers.DecimalField(max_digits=12, decimal_places=2)


class DemonstrativoSerializer(serializers.Serializer):
    ativos = InvestimentoDetalheSerializer(many=True)
    totais = TotaisCarteiraSerializer()
    distribuicao = DistribuicaoSerializer()
