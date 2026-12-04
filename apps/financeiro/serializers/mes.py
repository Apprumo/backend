from rest_framework import serializers

from apps.financeiro.serializers.campo_mes import CampoMes


class MesSerializer(serializers.Serializer):
    """Body de pagar, desfazer pagamento e encerrar: o mês (`AAAA-MM`)."""

    mes = CampoMes(required=False)
