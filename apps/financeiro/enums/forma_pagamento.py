from django.db import models


class FormaPagamento(models.TextChoices):
    """§4.1. No cartão e parcelado exigem cartão (J12, J13)."""

    A_VISTA = "a_vista", "À vista"
    CONTA_A_PAGAR = "conta_a_pagar", "Conta a pagar"
    CARTAO = "cartao", "No cartão"
    PARCELADO = "parcelado", "Parcelado"
    # Vale alimentação/refeição: já sai paga e só mexe no saldo do vale (§4.4).
    VALE = "vale", "No vale"


FORMAS_NO_CARTAO = (FormaPagamento.CARTAO, FormaPagamento.PARCELADO)
FORMAS_PAGAS_NA_HORA = (FormaPagamento.A_VISTA, FormaPagamento.VALE)
MINIMO_PARCELAS = 2
MAXIMO_PARCELAS = 48
