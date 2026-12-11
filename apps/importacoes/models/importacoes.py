from django.conf import settings
from django.db import models

from apps.comum.models.padrao import ModeloPadrao


class TipoImportacao(models.TextChoices):
    CONTA = "conta", "Extrato da conta"
    FATURA = "fatura", "Fatura do cartão"
    # Controle antigo em planilha: sem conta nem cartão; entradas e saídas juntas.
    PLANILHA = "planilha", "Planilha"


class SituacaoImportacao(models.TextChoices):
    REVISAO = "revisao", "Em revisão"
    CONFIRMADA = "confirmada", "Confirmada"


class Importacao(ModeloPadrao):
    """Um extrato lido (§13.2–§13.4). O arquivo é descartado; só ficam as linhas.

    Em revisão, `linhas` guarda o que foi lido e as correções. Confirmada, vira
    histórico: período, conta ou cartão, data e quantidade de lançamentos.
    """

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="importacoes",
    )
    tipo = models.CharField(max_length=10, choices=TipoImportacao.choices)
    conta = models.ForeignKey(
        "contas.ContaBancaria",
        on_delete=models.PROTECT,
        related_name="importacoes",
        null=True,
        blank=True,
    )
    cartao = models.ForeignKey(
        "cartoes.Cartao",
        on_delete=models.PROTECT,
        related_name="importacoes",
        null=True,
        blank=True,
    )
    periodo_inicio = models.DateField()
    periodo_fim = models.DateField()
    formato = models.CharField(max_length=5)
    situacao = models.CharField(
        max_length=12,
        choices=SituacaoImportacao.choices,
        default=SituacaoImportacao.REVISAO,
    )
    linhas = models.JSONField(default=list)
    quantidade = models.PositiveIntegerField(default=0)
    confirmada_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "importação"
        verbose_name_plural = "importações"
        ordering = ["-criado_em"]


class ModeloPlanilha(ModeloPadrao):
    """Jeito de ler a planilha de uma pessoa, salvo para as próximas importações.

    `mapeamento` segue `apps/importacoes/services/mapeamento.py`. Na prévia, o
    modelo cujo cabeçalho bate com o do arquivo novo é usado sozinho.
    """

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="modelos_planilha",
    )
    nome = models.CharField(max_length=60)
    mapeamento = models.JSONField(default=dict)

    class Meta:
        verbose_name = "modelo de planilha"
        verbose_name_plural = "modelos de planilha"
        ordering = ["nome"]
