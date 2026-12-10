from apps.comum.models.padrao import ModeloPadrao
from django.conf import settings
from django.db import models

from apps.amigos.enums.tipos import SituacaoAmizade


class Amizade(ModeloPadrao):
    """Convite e amizade entre dois usuários (§7.1).

    O convite é por e-mail. Se ainda não há conta com o e-mail, `convidado` fica
    nulo e o convite aparece para quem entrar com esse e-mail (sem revelar nada a
    quem convidou).
    """

    solicitante = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="amizades_enviadas",
    )
    convidado = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="amizades_recebidas",
        null=True,
        blank=True,
    )
    email_convidado = models.EmailField()
    situacao = models.CharField(
        max_length=10,
        choices=SituacaoAmizade.choices,
        default=SituacaoAmizade.PENDENTE,
    )
    respondido_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "amizade"
        verbose_name_plural = "amizades"
        ordering = ["criado_em"]
