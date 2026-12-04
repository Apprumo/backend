from django.db import models

from apps.comum.models.padrao import ModeloPadrao


class PagamentoFatura(ModeloPadrao):
    """Marca de paga da fatura de um cartão num mês (§8.2).

    A fatura em si não é gravada: período, total e situação são calculados. Tirar a
    marca de paga é exclusão lógica deste registro.
    """

    cartao = models.ForeignKey(
        "cartoes.Cartao",
        on_delete=models.PROTECT,
        related_name="pagamentos_fatura",
    )
    # Mês da fatura = mês do vencimento (primeiro dia).
    mes_referencia = models.DateField()

    class Meta:
        verbose_name = "pagamento de fatura"
        verbose_name_plural = "pagamentos de fatura"
        constraints = [
            models.UniqueConstraint(
                fields=["cartao", "mes_referencia"],
                condition=models.Q(excluido=False),
                name="pagamento_unico_por_cartao_e_mes",
            ),
        ]
