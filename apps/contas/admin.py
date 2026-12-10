from django.contrib import admin

from apps.contas.models import ContaBancaria


@admin.register(ContaBancaria)
class ContaBancariaAdmin(admin.ModelAdmin):
    list_display = ("apelido", "usuario", "banco", "tipo")
    list_filter = ("banco", "tipo", "excluido")
    readonly_fields = ("id", "criado_em", "atualizado_em", "excluido", "excluido_em")

    def has_delete_permission(self, request, obj=None):
        return False  # só exclusão lógica (docs/auditoria.md)
