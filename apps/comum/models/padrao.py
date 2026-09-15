import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.comum.excecoes import ExclusaoFisicaProibida
from apps.comum.managers.padrao import GerenciadorPadrao, GerenciadorTodos

_CAMPOS_SO_CRIACAO = frozenset({"criado_por", "criado_em"})


class ModeloPadrao(models.Model):
    """Trilha de criação, edição e exclusão lógica. Entidades herdam desta classe."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    criado_em = models.DateTimeField(auto_now_add=True)
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(app_label)s_%(class)s_criados",
    )
    atualizado_em = models.DateTimeField(null=True, blank=True)
    atualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(app_label)s_%(class)s_atualizados",
    )
    excluido = models.BooleanField(default=False)
    excluido_em = models.DateTimeField(null=True, blank=True)
    excluido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(app_label)s_%(class)s_excluidos",
    )

    objects = GerenciadorPadrao()
    todos = GerenciadorTodos()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        criando = self._state.adding
        update_fields = kwargs.get("update_fields")
        if not criando:
            so_criacao = (
                update_fields is not None
                and set(update_fields) <= _CAMPOS_SO_CRIACAO
            )
            if not so_criacao:
                self.atualizado_em = timezone.now()
                if update_fields is not None:
                    kwargs["update_fields"] = list(
                        set(update_fields) | {"atualizado_em"}
                    )
        super().save(*args, **kwargs)

    def delete(self, using=None, keep_parents=False):
        raise ExclusaoFisicaProibida("Use exclusão lógica (excluido).")

    def excluir_logicamente(self, por=None):
        agora = timezone.now()
        self.excluido = True
        self.excluido_em = agora
        self.excluido_por = por
        self.save(update_fields=["excluido", "excluido_em", "excluido_por"])
