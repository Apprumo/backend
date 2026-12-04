from django.contrib import admin

from apps.financeiro.models import Categoria, Despesa, Renda

SOMENTE_LEITURA = (
    "id",
    "criado_em",
    "atualizado_em",
    "excluido",
    "excluido_em",
    "excluido_por",
)


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nome", "usuario", "excluido", "criado_em")
    search_fields = ("nome",)
    readonly_fields = SOMENTE_LEITURA

    def has_delete_permission(self, request, obj=None):
        return False  # só exclusão lógica (docs/auditoria.md)


@admin.register(Despesa)
class DespesaAdmin(admin.ModelAdmin):
    list_display = ("descricao", "usuario", "forma_pagamento", "repeticao", "data")
    list_filter = ("forma_pagamento", "repeticao", "excluido")
    readonly_fields = SOMENTE_LEITURA

    def has_delete_permission(self, request, obj=None):
        return False  # só exclusão lógica (docs/auditoria.md)


@admin.register(Renda)
class RendaAdmin(admin.ModelAdmin):
    list_display = ("descricao", "usuario", "tipo", "mes_referencia")
    list_filter = ("tipo", "excluido")
    readonly_fields = SOMENTE_LEITURA

    def has_delete_permission(self, request, obj=None):
        return False  # só exclusão lógica (docs/auditoria.md)
