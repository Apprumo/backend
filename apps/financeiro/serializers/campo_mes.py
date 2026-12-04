from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.financeiro.helpers.mes import formatar_mes, ler_mes


@extend_schema_field(OpenApiTypes.STR)
class CampoMes(serializers.Field):
    """Mês como `AAAA-MM` no JSON; primeiro dia do mês no banco."""

    default_error_messages = {
        "invalido": "Informe o mês no formato AAAA-MM (de 2000 a 2100).",
    }

    def to_representation(self, valor):
        return formatar_mes(valor) if valor else None

    def to_internal_value(self, dado):
        mes = ler_mes(dado)
        if mes is None:
            self.fail("invalido")
        return mes
