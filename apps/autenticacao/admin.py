from django.contrib import admin

from apps.autenticacao.models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    list_display = ("email", "nome", "is_staff", "excluido", "excluido_em", "criado_em")
    search_fields = ("email", "nome")
    readonly_fields = (
        "id",
        "criado_em",
        "atualizado_em",
        "excluido",
        "excluido_em",
        "excluido_por",
    )
