from django.db import models

from apps.comum.models.padrao import ModeloPadrao


class PagamentoDespesa(ModeloPadrao):
    """Marca de paga de uma conta a pagar num mês.

    Um registro por despesa e mês, para a fixa poder ser paga mês a mês. Tirar a marca
    de paga é exclusão lógica deste registro. À vista não tem registro: nasce paga.
    """

    despesa = models.ForeignKey(
        "financeiro.Despesa",
        on_delete=models.PROTECT,
        related_name="pagamentos",
    )
    mes_referencia = models.DateField()

    class Meta:
        verbose_name = "pagamento de despesa"
        verbose_name_plural = "pagamentos de despesa"
        constraints = [
            models.UniqueConstraint(
                fields=["despesa", "mes_referencia"],
                condition=models.Q(excluido=False),
                name="pagamento_unico_por_despesa_e_mes",
            ),
        ]
