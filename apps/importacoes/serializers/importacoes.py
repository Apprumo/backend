import json
from decimal import Decimal

from rest_framework import serializers

from apps.amigos.serializers.amigos import CompartilhamentoSerializer
from apps.cartoes.models import Cartao
from apps.contas.models import ContaBancaria
from apps.importacoes.models import TipoImportacao
from apps.financeiro.enums.forma_pagamento import MAXIMO_PARCELAS, MINIMO_PARCELAS
from apps.importacoes.services.classificacao import (
    VIRA_CONTA,
    VIRA_FATURA,
    VIRA_PLANILHA,
)

CORRIGIVEIS_CONTA = (
    "despesa",
    "renda",
    "investimento",
    "aporte_objetivo",
    "resgate_objetivo",
    "ignorar",
)
CORRIGIVEIS_FATURA = ("compra", "estorno", "pagamento_fatura", "ignorar")
TODAS = {"conta": VIRA_CONTA, "fatura": VIRA_FATURA, "planilha": VIRA_PLANILHA}
CORRIGIVEIS = {
    "conta": CORRIGIVEIS_CONTA,
    "fatura": CORRIGIVEIS_FATURA,
    "planilha": VIRA_PLANILHA,
}


LETRA = r"^[A-Za-z]{1,2}$"
COLUNAS_OPCIONAIS = (
    "coluna_valor",
    "coluna_entrada",
    "coluna_saida",
    "coluna_tipo",
    "coluna_data",
    "coluna_categoria",
    "coluna_forma",
    "coluna_parcela",
)


def _coluna(obrigatoria=False):
    return serializers.RegexField(
        LETRA,
        required=obrigatoria,
        allow_null=not obrigatoria,
        allow_blank=not obrigatoria,
        error_messages={"invalid": "Use a letra da coluna, ex.: B."},
    )


class BlocoSerializer(serializers.Serializer):
    """Um bloco de linhas da aba (ver `services/mapeamento.py`)."""

    linha_cabecalho = serializers.IntegerField(min_value=0, max_value=5000)
    coluna_descricao = _coluna(obrigatoria=True)
    tipo = serializers.ChoiceField(
        choices=["saida", "entrada", "sinal", "coluna", "colunas_separadas"]
    )
    data = serializers.ChoiceField(choices=["coluna", "aba", "fixa"])
    mes_fixo = serializers.RegexField(
        r"^\d{4}-(0[1-9]|1[0-2])$", required=False, allow_null=True, allow_blank=True
    )
    parar_em = serializers.CharField(
        max_length=40, required=False, allow_blank=True, default="total"
    )
    marcar = serializers.BooleanField(required=False, default=True)
    so_abas_parecidas = serializers.BooleanField(required=False, default=True)
    cabecalhos = serializers.DictField(
        child=serializers.CharField(allow_blank=True, max_length=200), required=False
    )

    def get_fields(self):
        campos = super().get_fields()
        for nome in COLUNAS_OPCIONAIS:
            campos[nome] = _coluna()
        return campos

    def validate(self, attrs):
        for nome in ("coluna_descricao", *COLUNAS_OPCIONAIS):
            attrs[nome] = (attrs.get(nome) or "").upper() or None
        exige = {
            "saida": ("coluna_valor",),
            "entrada": ("coluna_valor",),
            "sinal": ("coluna_valor",),
            "coluna": ("coluna_valor", "coluna_tipo"),
            "colunas_separadas": ("coluna_entrada", "coluna_saida"),
        }[attrs["tipo"]]
        if attrs["data"] == "coluna":
            exige += ("coluna_data",)
        faltam = {nome: "Escolha a coluna." for nome in exige if not attrs[nome]}
        if attrs["data"] == "fixa" and not attrs.get("mes_fixo"):
            faltam["mes_fixo"] = "Escolha o mês."
        if faltam:
            raise serializers.ValidationError(faltam)
        return attrs


class MapeamentoSerializer(serializers.Serializer):
    aba_exemplo = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default=""
    )
    ignorar_abas = serializers.ListField(
        child=serializers.CharField(max_length=100), max_length=200, default=list
    )
    ano = serializers.IntegerField(
        min_value=2000, max_value=2100, required=False, allow_null=True
    )
    blocos = BlocoSerializer(many=True, allow_empty=False, max_length=10)


def ler_mapeamento(valor):
    """Mapeamento vindo como JSON (multipart manda texto) → dict validado."""
    if valor in (None, ""):
        return None
    if isinstance(valor, str):
        try:
            valor = json.loads(valor)
        except ValueError as erro:
            raise serializers.ValidationError("Mapeamento inválido.") from erro
    corpo = MapeamentoSerializer(data=valor)
    if not corpo.is_valid():
        raise serializers.ValidationError(corpo.errors)
    return corpo.validated_data


class PreviaSerializer(serializers.Serializer):
    """Prévia da planilha: abas, sugestão e o resultado de um mapeamento."""

    arquivo = serializers.FileField(
        error_messages={"required": "Envie a planilha."},
    )
    mapeamento = serializers.JSONField(required=False, allow_null=True)
    # Ler sozinho mesmo havendo modelo salvo que sirva.
    sem_modelo = serializers.BooleanField(required=False, default=False)

    def validate_mapeamento(self, valor):
        return ler_mapeamento(valor)


class EnvioSerializer(serializers.Serializer):
    """Etapa 1 (§13.2). Conta ou cartão do próprio usuário; a planilha não tem
    nenhum dos dois e o período, se não vier, é o das datas lidas."""

    tipo = serializers.ChoiceField(choices=TipoImportacao.choices)
    conta = serializers.UUIDField(required=False, allow_null=True)
    cartao = serializers.UUIDField(required=False, allow_null=True)
    periodo_inicio = serializers.DateField(required=False, allow_null=True)
    periodo_fim = serializers.DateField(required=False, allow_null=True)
    arquivo = serializers.FileField(
        error_messages={"required": "Envie o arquivo do extrato."},
    )
    # Só na planilha: como ler (prévia) e, se pedir, salvar como modelo.
    mapeamento = serializers.JSONField(required=False, allow_null=True)
    salvar_modelo = serializers.BooleanField(required=False, default=False)
    nome_modelo = serializers.CharField(
        max_length=60, required=False, allow_blank=True, default=""
    )

    def validate_mapeamento(self, valor):
        return ler_mapeamento(valor)

    def validate(self, attrs):
        usuario = self.context["usuario"]
        if attrs.get("mapeamento") and attrs["tipo"] != TipoImportacao.PLANILHA:
            raise serializers.ValidationError(
                {"mapeamento": "Ajuste de colunas é só para planilha."}
            )
        if attrs.get("salvar_modelo"):
            if not attrs.get("mapeamento"):
                raise serializers.ValidationError(
                    {"nome_modelo": "Ajuste as colunas antes de salvar o modelo."}
                )
            if not attrs.get("nome_modelo", "").strip():
                raise serializers.ValidationError(
                    {"nome_modelo": "Dê um nome ao modelo."}
                )
        inicio, fim = attrs.get("periodo_inicio"), attrs.get("periodo_fim")
        if attrs["tipo"] != TipoImportacao.PLANILHA and (not inicio or not fim):
            raise serializers.ValidationError({"periodo_inicio": "Informe o período."})
        if inicio and fim and fim < inicio:
            raise serializers.ValidationError(
                {"periodo_fim": "O fim precisa ser depois do início."}
            )
        if attrs["tipo"] == TipoImportacao.PLANILHA:
            attrs["conta"], attrs["cartao"] = None, None
        elif attrs["tipo"] == TipoImportacao.CONTA:
            conta = ContaBancaria.objects.filter(
                usuario=usuario, pk=attrs.get("conta")
            ).first()
            if conta is None:
                raise serializers.ValidationError(
                    {"conta": "Escolha uma conta cadastrada em Contas bancárias."}
                )
            attrs["conta"], attrs["cartao"] = conta, None
        else:
            cartao = Cartao.objects.filter(
                usuario=usuario, pk=attrs.get("cartao")
            ).first()
            if cartao is None:
                raise serializers.ValidationError({"cartao": "Escolha um cartão."})
            attrs["cartao"], attrs["conta"] = cartao, None
        return attrs


class CorrecaoSerializer(serializers.Serializer):
    """Corrigir uma linha na revisão (§13.4). Só os campos enviados mudam."""

    data = serializers.DateField(required=False)
    descricao = serializers.CharField(max_length=120, required=False)
    valor = serializers.DecimalField(max_digits=14, decimal_places=2, required=False)
    vira = serializers.CharField(required=False)
    categoria = serializers.UUIDField(required=False, allow_null=True)
    categoria_nome = serializers.CharField(
        max_length=80, required=False, allow_null=True, allow_blank=True
    )
    investimento = serializers.UUIDField(required=False, allow_null=True)
    objetivo = serializers.UUIDField(required=False, allow_null=True)
    cartao = serializers.UUIDField(required=False, allow_null=True)
    numero_parcelas = serializers.IntegerField(
        required=False, allow_null=True, min_value=MINIMO_PARCELAS, max_value=MAXIMO_PARCELAS
    )
    selecionada = serializers.BooleanField(required=False)
    compartilhamento = serializers.JSONField(required=False, allow_null=True)

    def validate_valor(self, valor):
        if valor <= Decimal("0"):
            raise serializers.ValidationError("O valor precisa ser maior que zero.")
        return valor

    def validate(self, attrs):
        importacao = self.context["importacao"]
        linha = self.context["linha"]
        if "vira" in attrs:
            base = CORRIGIVEIS[importacao.tipo]
            todas = TODAS[importacao.tipo]
            if attrs["vira"] not in todas or (
                attrs["vira"] not in base and attrs["vira"] != linha["vira"]
            ):
                raise serializers.ValidationError({"vira": "Opção inválida."})
        divisao = attrs.get("compartilhamento")
        if divisao:
            corpo = CompartilhamentoSerializer(
                data=divisao, context={"usuario": importacao.usuario}
            )
            if not corpo.is_valid():
                raise serializers.ValidationError({"compartilhamento": corpo.errors})
            attrs["compartilhamento"] = {
                "divisao": corpo.validated_data["divisao"],
                "amigos": [str(a.pk) for a in corpo.validated_data["amizades"]],
                "partes": {
                    str(k): str(v) for k, v in corpo.validated_data["partes"].items()
                },
            }
        return attrs


def aplicar_correcao(linha, dados):
    for campo in ("descricao", "vira", "selecionada", "compartilhamento"):
        if campo in dados:
            linha[campo] = dados[campo]
    if "categoria_nome" in dados:
        linha["categoria_nome"] = (dados["categoria_nome"] or "").strip() or None
    if dados.get("categoria"):
        linha["categoria_nome"] = None
    if "data" in dados:
        linha["data"] = dados["data"].isoformat()
    if "valor" in dados:
        linha["valor"] = str(dados["valor"])
    for campo in ("categoria", "investimento", "objetivo", "cartao"):
        if campo in dados:
            linha[campo] = str(dados[campo]) if dados[campo] else None
    if "numero_parcelas" in dados:
        linha["numero_parcelas"] = dados["numero_parcelas"] or None
    return linha
