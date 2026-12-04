from django.db import models

from apps.comum.models.padrao import ModeloPadrao
from apps.investimentos.enums.tipos import TipoMovimentacaoInvestimento


class MovimentacaoInvestimento(ModeloPadrao):
    """Histórico do ativo (§12.3). Nunca é apagado, nem ao encerrar.

    Aporte com `tira_do_saldo` reduz o saldo do mês da `data` (§12.6); resgate
    devolve ao saldo do mês da `data`; atualização de valor não mexe no caixa.
    """

    investimento = models.ForeignKey(
        "investimentos.Investimento",
        on_delete=models.PROTECT,
        related_name="movimentacoes",
    )
    tipo = models.CharField(
        max_length=20,
        choices=TipoMovimentacaoInvestimento.choices,
    )
    valor = models.DecimalField(max_digits=14, decimal_places=2)
    data = models.DateField()
    tira_do_saldo = models.BooleanField(default=False)

    class Meta:
        verbose_name = "movimentação de investimento"
        verbose_name_plural = "movimentações de investimento"
        ordering = ["-data", "-criado_em"]
