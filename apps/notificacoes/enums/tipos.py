from django.db import models


class TipoNotificacao(models.TextChoices):
    """O que gerou o aviso (sino no topo). Cada tipo tem sua `rota` de destino."""

    CONVITE_AMIZADE = "convite_amizade", "Convite de amizade"
    CONVITE_ACEITO = "convite_aceito", "Convite aceito"
    CONVITE_RECUSADO = "convite_recusado", "Convite recusado"
    DESPESA_COMPARTILHADA = "despesa_compartilhada", "Despesa compartilhada"
    DESPESA_RECONHECIDA = "despesa_reconhecida", "Despesa reconhecida"
    DESPESA_NAO_RECONHECIDA = "despesa_nao_reconhecida", "Despesa não reconhecida"
