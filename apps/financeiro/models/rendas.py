from django.conf import settings
from django.db import models

from apps.comum.models.padrao import ModeloPadrao
from apps.financeiro.enums.tipo_renda import TipoRenda


class Renda(ModeloPadrao):
    """Renda do usuário (§6).

    `mes_referencia` é o primeiro dia do mês. A extra vale só nele; a fixa vale dele em
    diante até `encerrada_em` (primeiro dia do último mês em que vale).
    """

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="rendas",
    )
    descricao = models.CharField(max_length=120)
    valor = models.DecimalField(max_digits=14, decimal_places=2)
    tipo = models.CharField(max_length=10, choices=TipoRenda.choices)
    mes_referencia = models.DateField()
    encerrada_em = models.DateField(null=True, blank=True)
    # Vale alimentação/refeição: entra só no saldo do vale, não no da conta (§6.3).
    no_vale = models.BooleanField(default=False)

    class Meta:
        verbose_name = "renda"
        verbose_name_plural = "rendas"
        ordering = ["mes_referencia", "criado_em"]

    def __str__(self):
        return self.descricao
