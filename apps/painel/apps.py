from django.apps import AppConfig


class PainelConfig(AppConfig):
    """Só leitura: junta os números dos quadros do início (§14.5). Sem modelos."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.painel"
    label = "painel"
    verbose_name = "Painel inicial"
