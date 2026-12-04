from django.contrib import admin

from apps.investimentos.models import Investimento

SOMENTE_LEITURA = (
    "id",
    "criado_em",
    "atualizado_em",
    "excluido",
    "excluido_em",
    "excluido_por",
)


@admin.register(Investimento)
class InvestimentoAdmin(admin.ModelAdmin):
    list_display = ("nome", "usuario", "tipo", "instituicao", "status")
    list_filter = ("tipo", "status", "excluido")
    readonly_fields = SOMENTE_LEITURA

    def has_delete_permission(self, request, obj=None):
        return False  # só exclusão lógica (docs/auditoria.md)
