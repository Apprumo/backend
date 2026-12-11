from django.db import models


class TipoObjetivo(models.TextChoices):
    OBJETIVO = "objetivo", "Objetivo"
    RESERVA_EMERGENCIA = "reserva_emergencia", "Reserva de emergência"


class ModeloReserva(models.TextChoices):
    """§11.1. O número é quantos meses de gastos fixos."""

    TRES = "3", "3 meses (básica)"
    SEIS = "6", "6 meses (a mais indicada)"
    DOZE = "12", "12 meses (renda instável)"
    PERSONALIZADO = "personalizado", "Personalizar"


class StatusObjetivo(models.TextChoices):
    """`concluido` é calculado: guardado ≥ alvo. Gravados: ativo e pausado."""

    ATIVO = "ativo", "Ativo"
    PAUSADO = "pausado", "Pausado"
    CONCLUIDO = "concluido", "Concluído"


class TipoMovimentacao(models.TextChoices):
    APORTE = "aporte", "Aporte"
    RESGATE = "resgate", "Resgate"


class OrigemMovimentacao(models.TextChoices):
    MANUAL = "manual", "Manual"
    GUARDAR_TODO_MES = "guardar_todo_mes", "Guardar todo mês"
    EXCLUSAO = "exclusao", "Exclusão do objetivo"
    SALDO_INICIAL = "saldo_inicial", "Já guardado antes"
    IMPORTACAO = "importacao", "Importação de extrato"


class SituacaoConfirmacao(models.TextChoices):
    PENDENTE = "pendente", "Pendente"
    CONFIRMADO = "confirmado", "Confirmado"
    OUTRO_VALOR = "outro_valor", "Enviei outro valor"
    NAO_ENVIADO = "nao_enviado", "Não enviei"
