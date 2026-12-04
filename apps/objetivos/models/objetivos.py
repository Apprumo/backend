from django.conf import settings
from django.db import models

from apps.comum.models.padrao import ModeloPadrao
from apps.objetivos.enums.tipos import ModeloReserva, StatusObjetivo, TipoObjetivo


class Objetivo(ModeloPadrao):
    """Dinheiro guardado para algo (§10). A reserva de emergência é um tipo (§11.1).

    Guardado, alvo da reserva por modelo, média mensal, progresso e previsão são
    calculados em `services/calculos.py`.
    """

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="objetivos",
    )
    nome = models.CharField(max_length=80)
    tipo = models.CharField(
        max_length=20,
        choices=TipoObjetivo.choices,
        default=TipoObjetivo.OBJETIVO,
    )
    # Obrigatório no objetivo; na reserva por modelo, nulo (calculado).
    valor_alvo = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
    )
    # Primeiro dia do mês alvo. Obrigatória no objetivo, opcional na reserva.
    data_alvo = models.DateField(null=True, blank=True)
    modelo_reserva = models.CharField(
        max_length=15,
        choices=ModeloReserva.choices,
        null=True,
        blank=True,
    )
    meses_reserva = models.PositiveSmallIntegerField(null=True, blank=True)
    valor_fixo_reserva = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
    )
    descricao = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=10,
        choices=StatusObjetivo.choices,
        default=StatusObjetivo.ATIVO,
    )

    class Meta:
        verbose_name = "objetivo"
        verbose_name_plural = "objetivos"
        ordering = ["criado_em"]
        constraints = [
            models.UniqueConstraint(
                fields=["usuario"],
                condition=models.Q(tipo="reserva_emergencia", excluido=False),
                name="uma_reserva_por_usuario",
            ),
        ]

    def __str__(self):
        return self.nome
