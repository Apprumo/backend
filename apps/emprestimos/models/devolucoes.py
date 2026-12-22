from django.db import models

from apps.comum.models.padrao import ModeloPadrao


class Devolucao(ModeloPadrao):
    """Pagamento, total ou parcial, que abate um empréstimo (§EMP-03)."""

    emprestimo = models.ForeignKey(
        "emprestimos.Emprestimo",
        on_delete=models.PROTECT,
        related_name="devolucoes",
    )
    valor = models.DecimalField(max_digits=14, decimal_places=2)
    data = models.DateField()

    class Meta:
        verbose_name = "devolução"
        verbose_name_plural = "devoluções"
        ordering = ["data", "criado_em"]

    def __str__(self):
        return f"{self.emprestimo_id} {self.valor}"
