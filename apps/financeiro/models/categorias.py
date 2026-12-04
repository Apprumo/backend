from django.conf import settings
from django.db import models
from django.db.models.functions import Lower

from apps.comum.models.padrao import ModeloPadrao


class Categoria(ModeloPadrao):
    """Classificação de despesas do usuário. Não define limite nem valor (§3)."""

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="categorias",
    )
    nome = models.CharField(max_length=80)

    class Meta:
        verbose_name = "categoria"
        verbose_name_plural = "categorias"
        ordering = ["nome"]
        constraints = [
            models.UniqueConstraint(
                Lower("nome"),
                "usuario",
                condition=models.Q(excluido=False),
                name="categoria_nome_unico_por_usuario",
            ),
        ]

    def __str__(self):
        return self.nome
