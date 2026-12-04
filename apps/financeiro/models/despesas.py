from django.conf import settings
from django.db import models

from apps.comum.models.padrao import ModeloPadrao
from apps.financeiro.enums.forma_pagamento import FormaPagamento
from apps.financeiro.enums.repeticao import Repeticao


class Despesa(ModeloPadrao):
    """Despesa do usuário (§4).

    `data` é a data do pagamento (à vista), do vencimento (conta a pagar) ou da compra
    (cartão e parcelado). Na fixa, é a primeira ocorrência; nos meses seguintes vale o
    mesmo dia (ou o último dia do mês, se ele for menor). No cartão, a despesa entra no
    mês da fatura (`apps/cartoes`); no parcelado, cada parcela entra no mês da fatura
    dela (`apps/parcelamentos`). A situação é calculada (`services/despesas_do_mes.py`).
    """

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="despesas",
    )
    categoria = models.ForeignKey(
        "financeiro.Categoria",
        on_delete=models.PROTECT,
        related_name="despesas",
    )
    descricao = models.CharField(max_length=120)
    observacao = models.TextField(blank=True, default="")
    valor = models.DecimalField(max_digits=14, decimal_places=2)
    forma_pagamento = models.CharField(max_length=20, choices=FormaPagamento.choices)
    repeticao = models.CharField(
        max_length=10,
        choices=Repeticao.choices,
        default=Repeticao.VARIAVEL,
    )
    data = models.DateField()
    # Só na fixa: primeiro dia do último mês em que ela vale. Nulo = continua.
    encerrada_em = models.DateField(null=True, blank=True)
    # Só no cartão e no parcelado.
    cartao = models.ForeignKey(
        "cartoes.Cartao",
        on_delete=models.PROTECT,
        related_name="despesas",
        null=True,
        blank=True,
    )
    # Só no parcelado (2 a 48).
    numero_parcelas = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        verbose_name = "despesa"
        verbose_name_plural = "despesas"
        ordering = ["data", "criado_em"]

    def __str__(self):
        return self.descricao
