from django.db import models

from apps.comum.models.padrao import ModeloPadrao


class Parcela(ModeloPadrao):
    """Parcela do plano de devolução de um empréstimo (opcional, §EMP-09).

    Gerada pelo backend ao criar o empréstimo com `quantidade_parcelas`
    (`services/parcelas.py`): total ÷ n truncado, com a diferença de centavos
    na última — mesmo padrão de `apps.parcelamentos.Parcela`. `valor_pago` é
    atualizado por `services/devolucoes.py` a cada devolução.
    """

    emprestimo = models.ForeignKey(
        "emprestimos.Emprestimo",
        on_delete=models.PROTECT,
        related_name="parcelas",
    )
    numero = models.PositiveSmallIntegerField()
    valor_acordado = models.DecimalField(max_digits=14, decimal_places=2)
    valor_pago = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    paga = models.BooleanField(default=False)
    paga_em = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = "parcela de empréstimo"
        verbose_name_plural = "parcelas de empréstimo"
        ordering = ["emprestimo", "numero"]
        constraints = [
            models.UniqueConstraint(
                fields=["emprestimo", "numero"],
                condition=models.Q(excluido=False),
                name="parcela_emprestimo_unica_por_numero",
            ),
        ]

    def __str__(self):
        return f"{self.emprestimo_id} {self.numero}"
