from django.contrib import admin

from apps.notificacoes.models import Notificacao

SOMENTE_LEITURA = (
    "id",
    "usuario",
    "tipo",
    "mensagem",
    "rota",
    "criado_em",
    "atualizado_em",
)


@admin.register(Notificacao)
class NotificacaoAdmin(admin.ModelAdmin):
    list_display = ("usuario", "tipo", "lida", "criado_em")
    list_filter = ("tipo", "lida")
    search_fields = ("usuario__email", "mensagem")
    readonly_fields = SOMENTE_LEITURA

    def has_delete_permission(self, request, obj=None):
        return False  # só exclusão lógica (docs/auditoria.md)
