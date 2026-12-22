from django.contrib import admin

from apps.emprestimos.models import Devolucao, Emprestimo, Parcela

SOMENTE_LEITURA = (
    "id",
    "criado_em",
    "atualizado_em",
    "excluido",
    "excluido_em",
    "excluido_por",
)


@admin.register(Emprestimo)
class EmprestimoAdmin(admin.ModelAdmin):
    list_display = ("usuario", "tipo", "valor_total", "finalizado", "criado_em")
    list_filter = ("tipo", "finalizado", "excluido")
    readonly_fields = SOMENTE_LEITURA

    def has_delete_permission(self, request, obj=None):
        return False  # só exclusão lógica (docs/auditoria.md)


@admin.register(Parcela)
class ParcelaAdmin(admin.ModelAdmin):
    list_display = ("emprestimo", "numero", "valor_acordado", "valor_pago", "paga")
    readonly_fields = SOMENTE_LEITURA

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Devolucao)
class DevolucaoAdmin(admin.ModelAdmin):
    list_display = ("emprestimo", "valor", "data")
    readonly_fields = SOMENTE_LEITURA

    def has_delete_permission(self, request, obj=None):
        return False
