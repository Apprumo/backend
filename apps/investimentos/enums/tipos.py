from django.db import models


class TipoAtivo(models.TextChoices):
    """§12.2."""

    RENDA_FIXA = "renda_fixa", "Renda fixa"
    ACAO = "acao", "Ações"
    FII = "fii", "Fundos imobiliários"
    TESOURO = "tesouro", "Tesouro Direto"
    CRIPTO = "cripto", "Cripto"
    FUNDO = "fundo", "Fundos"
    OUTRO = "outro", "Outros"


class StatusAtivo(models.TextChoices):
    ATIVO = "ativo", "Ativo"
    ENCERRADO = "encerrado", "Encerrado"


class TipoMovimentacaoInvestimento(models.TextChoices):
    """§12.3. Só aporte e resgate mexem no caixa; atualização só na marcação."""

    APORTE = "aporte", "Aporte"
    RESGATE = "resgate", "Resgate"
    ATUALIZACAO_VALOR = "atualizacao_valor", "Atualização de valor"
