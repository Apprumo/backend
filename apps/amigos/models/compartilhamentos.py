from django.conf import settings
from django.db import models

from apps.amigos.enums.tipos import FormaDivisao, SituacaoParticipacao
from apps.comum.models.padrao import ModeloPadrao


class Compartilhamento(ModeloPadrao):
    """Uma despesa dividida com amigos (§7.2). A parte de quem lançou é o restante."""

    despesa = models.OneToOneField(
        "financeiro.Despesa",
        on_delete=models.PROTECT,
        related_name="compartilhamento",
    )
    divisao = models.CharField(max_length=10, choices=FormaDivisao.choices)

    class Meta:
        verbose_name = "compartilhamento"
        verbose_name_plural = "compartilhamentos"


class Participacao(ModeloPadrao):
    """A parte de um amigo numa despesa compartilhada (§7.3, §7.4).

    `valor_parte` é sobre o valor da despesa (no parcelado, o total; na fixa, o do
    mês). Em cada mês a parte é proporcional ao valor daquele mês.
    """

    compartilhamento = models.ForeignKey(
        "amigos.Compartilhamento",
        on_delete=models.PROTECT,
        related_name="participacoes",
    )
    amizade = models.ForeignKey(
        "amigos.Amizade",
        on_delete=models.PROTECT,
        related_name="participacoes",
    )
    participante = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="participacoes",
    )
    valor_parte = models.DecimalField(max_digits=14, decimal_places=2)
    # Só na divisão por % da renda; o amigo vê isto, nunca a renda.
    percentual = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )
    situacao = models.CharField(
        max_length=20,
        choices=SituacaoParticipacao.choices,
        default=SituacaoParticipacao.AGUARDANDO,
    )
    categoria_participante = models.ForeignKey(
        "financeiro.Categoria",
        on_delete=models.PROTECT,
        related_name="participacoes",
        null=True,
        blank=True,
    )
    respondido_em = models.DateTimeField(null=True, blank=True)
    lembrete_enviado_em = models.DateTimeField(null=True, blank=True)
    valor_acertado = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
    )

    class Meta:
        verbose_name = "participação"
        verbose_name_plural = "participações"
        ordering = ["criado_em"]


class Acerto(ModeloPadrao):
    """Pagamento entre amigos (§7.5). Não é renda nem despesa."""

    amizade = models.ForeignKey(
        "amigos.Amizade",
        on_delete=models.PROTECT,
        related_name="acertos",
    )
    credor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="acertos_recebidos",
    )
    devedor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="acertos_pagos",
    )
    valor = models.DecimalField(max_digits=14, decimal_places=2)
    data = models.DateField()

    class Meta:
        verbose_name = "acerto"
        verbose_name_plural = "acertos"
        ordering = ["-data", "-criado_em"]
