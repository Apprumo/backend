from django.db import models


class SituacaoFatura(models.TextChoices):
    """§8.2. Calculada; só a marca de paga é gravada."""

    ABERTA = "aberta", "Aberta"
    FECHADA_A_PAGAR = "fechada_a_pagar", "Fechada · a pagar"
    PAGA = "paga", "Paga"
    ATRASADA = "atrasada", "Atrasada"
