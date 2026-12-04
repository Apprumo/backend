from django.db import models


class TipoRenda(models.TextChoices):
    FIXA = "fixa", "Fixa"
    EXTRA = "extra", "Extra"
