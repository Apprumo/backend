from django.conf import settings
from django.db import models

from apps.autenticacao.enums.modo_tema import ModoTema
from apps.autenticacao.enums.paleta import Paleta
from apps.comum.models.padrao import ModeloPadrao


class PreferenciaAparencia(ModeloPadrao):
    """Modo e paleta do usuário (§14.2). Vale em qualquer aparelho em que ele entrar."""

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="preferencia_aparencia",
    )
    modo = models.CharField(
        max_length=10,
        choices=ModoTema.choices,
        default=ModoTema.SISTEMA,
    )
    paleta = models.CharField(
        max_length=20,
        choices=Paleta.choices,
        default=Paleta.AZUL,
    )
    # Só na paleta personalizada. `#RRGGBB`.
    cor_primaria = models.CharField(max_length=7, null=True, blank=True)
    cores_graficos = models.JSONField(default=list, blank=True)

    class Meta:
        verbose_name = "preferência de aparência"
        verbose_name_plural = "preferências de aparência"
