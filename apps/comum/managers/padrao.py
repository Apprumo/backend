from django.db import models

from apps.comum.excecoes import ExclusaoFisicaProibida


class QuerySetPadrao(models.QuerySet):
    def delete(self):
        raise ExclusaoFisicaProibida("Use exclusão lógica (excluido).")


class GerenciadorPadrao(models.Manager.from_queryset(QuerySetPadrao)):
    def get_queryset(self):
        return super().get_queryset().filter(excluido=False)


class GerenciadorTodos(models.Manager.from_queryset(QuerySetPadrao)):
    def get_queryset(self):
        return super().get_queryset()
