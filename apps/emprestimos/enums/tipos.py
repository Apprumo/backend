from django.db import models


class TipoEmprestimo(models.TextChoices):
    """Concedido: o usuário emprestou. Tomado: o usuário pegou emprestado."""

    CONCEDIDO = "concedido", "Concedido"
    TOMADO = "tomado", "Tomado"
