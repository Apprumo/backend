from django.db import models


class ModoTema(models.TextChoices):
    CLARO = "claro", "Claro"
    ESCURO = "escuro", "Escuro"
    SISTEMA = "sistema", "Seguir o sistema"
