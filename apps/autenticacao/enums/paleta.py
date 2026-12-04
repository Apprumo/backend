from django.db import models


class Paleta(models.TextChoices):
    """Lista fechada (§14.3). As cores de cada uma vivem no frontend (tokens.css)."""

    AZUL = "azul", "Azul"
    ARDOSIA = "ardosia", "Ardósia (da marca)"
    VERDE = "verde", "Verde"
    ROXO = "roxo", "Roxo"
    LARANJA = "laranja", "Laranja"
    GRAFITE = "grafite", "Grafite"
    PERSONALIZADA = "personalizada", "Personalizada"
