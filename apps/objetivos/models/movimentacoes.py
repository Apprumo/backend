from django.db import models

from apps.comum.models.padrao import ModeloPadrao
from apps.objetivos.enums.tipos import OrigemMovimentacao, TipoMovimentacao


class MovimentacaoObjetivo(ModeloPadrao):
    """Aporte ou resgate (§10.4). É o histórico do objetivo e nunca é apagado.

    Aporte tira do saldo do mês da `data`; resgate devolve. Excluir o objetivo gera um
    resgate do guardado (origem `exclusao`) no dia da exclusão.
    """

    objetivo = models.ForeignKey(
        "objetivos.Objetivo",
        on_delete=models.PROTECT,
        related_name="movimentacoes",
    )
    tipo = models.CharField(max_length=10, choices=TipoMovimentacao.choices)
    valor = models.DecimalField(max_digits=14, decimal_places=2)
    data = models.DateField()
    origem = models.CharField(
        max_length=20,
        choices=OrigemMovimentacao.choices,
        default=OrigemMovimentacao.MANUAL,
    )

    class Meta:
        verbose_name = "movimentação de objetivo"
        verbose_name_plural = "movimentações de objetivo"
        ordering = ["-data", "-criado_em"]
