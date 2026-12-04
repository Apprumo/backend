from django.db import models


class FormaPagamento(models.TextChoices):
    """Formas do MVP. Cartão e parcelado entram na Fase 2 (J12, J13)."""

    A_VISTA = "a_vista", "À vista"
    CONTA_A_PAGAR = "conta_a_pagar", "Conta a pagar"
