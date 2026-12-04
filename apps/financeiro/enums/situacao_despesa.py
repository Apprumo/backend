from django.db import models


class SituacaoDespesa(models.TextChoices):
    """Calculada pelo backend a cada consulta; não é gravada."""

    PAGA = "paga", "Paga"
    A_PAGAR = "a_pagar", "A pagar"
    ATRASADA = "atrasada", "Atrasada"
