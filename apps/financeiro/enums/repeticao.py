from django.db import models


class Repeticao(models.TextChoices):
    VARIAVEL = "variavel", "Só desta vez"
    FIXA = "fixa", "Fixa, todo mês"
