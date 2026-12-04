from django.conf import settings
from django.db import models

from apps.comum.models.padrao import ModeloPadrao
from apps.investimentos.enums.tipos import StatusAtivo, TipoAtivo


class Investimento(ModeloPadrao):
    """Ativo da carteira (§12.2). Cadastro manual.

    `valor_aplicado` e `valor_atual` são a posição de hoje e só mudam pelos serviços
    de `services/operacoes.py`, que também gravam a movimentação (histórico).
    """

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="investimentos",
    )
    nome = models.CharField(max_length=80)
    tipo = models.CharField(max_length=20, choices=TipoAtivo.choices)
    instituicao = models.CharField(max_length=80)
    valor_aplicado = models.DecimalField(max_digits=14, decimal_places=2)
    valor_atual = models.DecimalField(max_digits=14, decimal_places=2)
    quantidade = models.DecimalField(
        max_digits=18,
        decimal_places=8,
        null=True,
        blank=True,
    )
    data_aplicacao_inicial = models.DateField(null=True, blank=True)
    observacao = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=10,
        choices=StatusAtivo.choices,
        default=StatusAtivo.ATIVO,
    )

    class Meta:
        verbose_name = "investimento"
        verbose_name_plural = "investimentos"
        ordering = ["nome", "criado_em"]

    def __str__(self):
        return self.nome
