from django.conf import settings
from django.db import models

from apps.comum.models.padrao import ModeloPadrao


class SessaoEncerrada(ModeloPadrao):
    """Sessão de um dispositivo encerrada pelo "Sair": o access dela é recusado na hora."""

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="sessoes_encerradas",
    )
    sessao = models.UUIDField(unique=True)

    class Meta:
        verbose_name = "sessão encerrada"
        verbose_name_plural = "sessões encerradas"
