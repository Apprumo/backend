from django.conf import settings
from django.db import models

from apps.comum.models.padrao import ModeloPadrao
from apps.notificacoes.enums.tipos import TipoNotificacao


class Notificacao(ModeloPadrao):
    """Aviso de algo que aconteceu e pode interessar ao usuário (sino no topo, J31)."""

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="notificacoes",
    )
    tipo = models.CharField(max_length=30, choices=TipoNotificacao.choices)
    mensagem = models.CharField(max_length=240)
    # Rota do SPA para onde o clique leva (ex.: "/amigos"). Vazio: só informativo.
    rota = models.CharField(max_length=200, blank=True, default="")
    lida = models.BooleanField(default=False)
    lida_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "notificação"
        verbose_name_plural = "notificações"
        ordering = ["-criado_em"]
