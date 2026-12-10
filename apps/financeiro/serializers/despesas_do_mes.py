from rest_framework import serializers

from apps.financeiro.serializers.campo_mes import CampoMes


class CategoriaResumidaSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    nome = serializers.CharField()


class CartaoResumidoSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    nome = serializers.CharField()


class DespesaDoMesSerializer(serializers.Serializer):
    """Uma despesa num mês (`helpers.ocorrencia.OcorrenciaDespesa`).

    `valor` é o que conta no mês (no parcelado, a parcela; na compartilhada, a sua
    parte). `valor_cheio` é o do mês antes da divisão; `valor_total`, o da despesa.
    `de_amigo`: parte do usuário numa despesa lançada por um amigo (`id` é o da
    participação; não abre em `/despesas/{id}/`).
    """

    id = serializers.UUIDField(source="despesa.id")
    descricao = serializers.CharField(source="despesa.descricao")
    observacao = serializers.CharField(source="despesa.observacao")
    valor = serializers.DecimalField(max_digits=14, decimal_places=2)
    valor_total = serializers.DecimalField(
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
    cartao = CartaoResumidoSerializer(source="despesa.cartao", allow_null=True)
    parcela = serializers.SerializerMethodField()
    valor_cheio = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        allow_null=True,
    )
    compartilhamento = serializers.JSONField(allow_null=True)
    de_amigo = serializers.BooleanField()

    def get_parcela(self, ocorrencia) -> dict | None:
        if ocorrencia.parcela_numero is None:
            return None
        return {
            "numero": ocorrencia.parcela_numero,
            "total": ocorrencia.despesa.numero_parcelas,
        }
