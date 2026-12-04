from django.conf import settings
from django.db import models

from apps.comum.models.padrao import ModeloPadrao


class Cartao(ModeloPadrao):
    """Cartão de crédito do usuário (§8.1).

    Nunca guarda o número completo, a validade nem o código de segurança: só o final.
    """

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="cartoes",
    )
    nome = models.CharField(max_length=80)
    final = models.CharField(max_length=4, null=True, blank=True)
    limite = models.DecimalField(max_digits=14, decimal_places=2)
    dia_fechamento = models.PositiveSmallIntegerField()
    dia_vencimento = models.PositiveSmallIntegerField()

    class Meta:
        verbose_name = "cartão"
        verbose_name_plural = "cartões"
        ordering = ["nome"]

    def __str__(self):
        return self.nome
