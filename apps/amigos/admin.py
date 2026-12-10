from django.contrib import admin

from apps.amigos.models import Amizade

SOMENTE_LEITURA = (
    "id",
    "criado_em",
    "atualizado_em",
    "excluido",
    "excluido_em",
    "excluido_por",
)


@admin.register(Amizade)
class AmizadeAdmin(admin.ModelAdmin):
    list_display = ("solicitante", "email_convidado", "situacao", "criado_em")
    list_filter = ("situacao", "excluido")
    readonly_fields = SOMENTE_LEITURA

    def has_delete_permission(self, request, obj=None):
        return False  # só exclusão lógica (docs/auditoria.md)
