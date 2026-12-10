from apps.comum.models.padrao import ModeloPadrao
from django.conf import settings
from django.db import models

from apps.contas.helpers.bancos import BANCOS


class TipoConta(models.TextChoices):
    CORRENTE = "corrente", "Conta corrente"
    DIGITAL = "digital", "Conta digital"
    POUPANCA = "poupanca", "Poupança"


class ContaBancaria(ModeloPadrao):
    """De onde vêm os extratos (§13.1). Não guarda senha nem se conecta ao banco."""

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="contas_bancarias",
    )
    banco = models.CharField(max_length=30, choices=BANCOS)
    tipo = models.CharField(max_length=10, choices=TipoConta.choices)
    apelido = models.CharField(max_length=60)

    class Meta:
        verbose_name = "conta bancária"
        verbose_name_plural = "contas bancárias"
        ordering = ["apelido", "criado_em"]

    def __str__(self):
        return self.apelido
