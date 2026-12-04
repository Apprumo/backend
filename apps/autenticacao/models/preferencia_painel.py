from django.conf import settings
from django.db import models

from apps.comum.models.padrao import ModeloPadrao


class PreferenciaPainel(ModeloPadrao):
    """Organização do início e do gráfico da carteira (§14.5, §14.6).

    O JSON é validado contra a lista fechada de `helpers/painel.py` antes de gravar.
    """

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="preferencia_painel",
    )
    quadros = models.JSONField(default=list, blank=True)
    resumo = models.JSONField(default=list, blank=True)
    grafico_carteira = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = "preferência do painel"
        verbose_name_plural = "preferências do painel"
