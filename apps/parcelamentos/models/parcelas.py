from django.db import models

from apps.comum.models.padrao import ModeloPadrao


class Parcela(ModeloPadrao):
    """Parcela de uma compra parcelada no cartão (§5).

    Gerada pelo backend. O mês da fatura e o vencimento não são gravados: saem da data
    da compra, do cartão e do número (`services/parcelas.py`), então mudar o dia de
    fechamento do cartão já reflete em todas.
    """

    despesa = models.ForeignKey(
        "financeiro.Despesa",
        on_delete=models.PROTECT,
        related_name="parcelas",
    )
    numero = models.PositiveSmallIntegerField()
    valor = models.DecimalField(max_digits=14, decimal_places=2)
    paga = models.BooleanField(default=False)
    paga_em = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = "parcela"
        verbose_name_plural = "parcelas"
        ordering = ["despesa", "numero"]
        constraints = [
            models.UniqueConstraint(
                fields=["despesa", "numero"],
                condition=models.Q(excluido=False),
                name="parcela_unica_por_numero",
            ),
        ]

    def __str__(self):
        return f"{self.despesa} {self.numero}"
