from django.conf import settings
from django.db import models

from apps.comum.models.padrao import ModeloPadrao
from apps.objetivos.enums.tipos import SituacaoConfirmacao


class PlanoGuardar(ModeloPadrao):
    """Guardar todo mês (§11.3): dia do lembrete. Um por usuário."""

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="plano_guardar",
    )
    dia_lembrete = models.PositiveSmallIntegerField(default=5)

    class Meta:
        verbose_name = "plano de guardar todo mês"
        verbose_name_plural = "planos de guardar todo mês"


class ItemPlanoGuardar(ModeloPadrao):
    """Quanto guardar por mês em cada objetivo."""

    plano = models.ForeignKey(
        "objetivos.PlanoGuardar",
        on_delete=models.PROTECT,
        related_name="itens",
    )
    objetivo = models.ForeignKey(
        "objetivos.Objetivo",
        on_delete=models.PROTECT,
        related_name="itens_plano",
    )
    valor_planejado = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        verbose_name = "item do plano de guardar"
        verbose_name_plural = "itens do plano de guardar"
        constraints = [
            models.UniqueConstraint(
                fields=["plano", "objetivo"],
                condition=models.Q(excluido=False),
                name="um_item_por_objetivo_no_plano",
            ),
        ]


class ConfirmacaoGuardar(ModeloPadrao):
    """Resposta do usuário no mês para um objetivo do plano.

    Pendente não é gravada (é a ausência de confirmação). Só confirmado e outro valor
    geram aporte (`movimentacao`); corrigir troca a movimentação.
    """

    objetivo = models.ForeignKey(
        "objetivos.Objetivo",
        on_delete=models.PROTECT,
        related_name="confirmacoes",
    )
    mes_referencia = models.DateField()
    situacao = models.CharField(max_length=15, choices=SituacaoConfirmacao.choices)
    valor_planejado = models.DecimalField(max_digits=14, decimal_places=2)
    valor_enviado = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
    )
    movimentacao = models.ForeignKey(
        "objetivos.MovimentacaoObjetivo",
        on_delete=models.PROTECT,
        related_name="+",
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "confirmação de guardar todo mês"
        verbose_name_plural = "confirmações de guardar todo mês"
        constraints = [
            models.UniqueConstraint(
                fields=["objetivo", "mes_referencia"],
                condition=models.Q(excluido=False),
                name="uma_confirmacao_por_objetivo_e_mes",
            ),
        ]
