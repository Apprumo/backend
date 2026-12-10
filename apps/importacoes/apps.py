from django.apps import AppConfig


class ImportacoesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.importacoes"
    label = "importacoes"
    verbose_name = "Importação de extrato e fatura"
