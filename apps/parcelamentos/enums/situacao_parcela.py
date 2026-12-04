from django.db import models


class SituacaoParcela(models.TextChoices):
    """§5.3. Calculada; não é gravada."""

    PAGA = "paga", "Paga"
    ATRASADA = "atrasada", "Atrasada"
    PROXIMA = "proxima", "Próxima parcela"
    FUTURA = "futura", "Parcela futura"
