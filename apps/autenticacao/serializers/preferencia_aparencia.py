from rest_framework import serializers

from apps.autenticacao.enums.paleta import Paleta
from apps.autenticacao.helpers.cores import (
    CONTRASTE_MINIMO,
    contraste_com_branco,
    eh_hex,
)
from apps.autenticacao.models import PreferenciaAparencia

QUANTIDADE_CORES_GRAFICOS = 7


class PreferenciaAparenciaSerializer(serializers.ModelSerializer):
    cor_primaria = serializers.CharField(
        allow_null=True,
        allow_blank=True,
        required=False,
        max_length=7,
    )
    cores_graficos = serializers.ListField(
        child=serializers.CharField(max_length=7),
        required=False,
        allow_empty=True,
    )

    class Meta:
        model = PreferenciaAparencia
        fields = ["modo", "paleta", "cor_primaria", "cores_graficos", "atualizado_em"]
        read_only_fields = ["atualizado_em"]

    def validate_cor_primaria(self, valor):
        if not valor:
            return None
        if not eh_hex(valor):
            raise serializers.ValidationError("Use o formato #RRGGBB.")
        return valor.upper()

    def validate_cores_graficos(self, valor):
        if not valor:
            return []
        if len(valor) != QUANTIDADE_CORES_GRAFICOS or not all(map(eh_hex, valor)):
            raise serializers.ValidationError(
                "Informe as 7 cores dos gráficos no formato #RRGGBB."
            )
        return [cor.upper() for cor in valor]

    def validate(self, attrs):
        atual = self.instance
        paleta = attrs.get("paleta", atual.paleta if atual else Paleta.AZUL)
        if paleta != Paleta.PERSONALIZADA:
            # Cores próprias só existem na personalizada.
            attrs["cor_primaria"] = None
            attrs["cores_graficos"] = []
            return attrs
        cor = attrs.get("cor_primaria", atual.cor_primaria if atual else None)
        if not cor:
            raise serializers.ValidationError(
                {"cor_primaria": "Escolha a cor principal da paleta personalizada."}
            )
        contraste = contraste_com_branco(cor)
        if contraste < CONTRASTE_MINIMO:
            raise serializers.ValidationError(
                {
                    "cor_primaria": (
                        f"Essa cor tem contraste {contraste:.1f}:1 com o texto branco "
                        "dos botões. O mínimo é 4,5:1: escolha um tom mais escuro."
                    )
                }
            )
        return attrs
