from django.db import models


class SituacaoAmizade(models.TextChoices):
    PENDENTE = "pendente", "Pendente"
    ACEITA = "aceita", "Aceita"
    RECUSADA = "recusada", "Recusada"
    CANCELADA = "cancelada", "Cancelada"
    REMOVIDA = "removida", "Removida"


class FormaDivisao(models.TextChoices):
    """§7.3."""

    IGUAL = "igual", "Partes iguais"
    RENDA = "renda", "% da renda"
    VALOR = "valor", "Valor de cada um"
    AMIGO = "amigo", "Compra do amigo"


class SituacaoParticipacao(models.TextChoices):
    """§7.4. `cancelada`: a amizade foi removida antes da resposta."""

    AGUARDANDO = "aguardando", "Aguardando reconhecer"
    RECONHECIDA = "reconhecida", "Reconhecida"
    NAO_RECONHECIDA = "nao_reconhecida", "Não reconhecida"
    CANCELADA = "cancelada", "Cancelada"
