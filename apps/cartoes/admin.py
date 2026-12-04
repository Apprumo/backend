from django.contrib import admin

from apps.cartoes.models import Cartao

SOMENTE_LEITURA = (
    "id",
    "criado_em",
    "atualizado_em",
    "excluido",
    "excluido_em",
    "excluido_por",
)


@admin.register(Cartao)
class CartaoAdmin(admin.ModelAdmin):
    list_display = ("nome", "usuario", "final", "dia_fechamento", "dia_vencimento")
    list_filter = ("excluido",)
    readonly_fields = SOMENTE_LEITURA

    def has_delete_permission(self, request, obj=None):
        return False  # só exclusão lógica (docs/auditoria.md)
