"""Mês de referência no formato `AAAA-MM`, guardado como o primeiro dia do mês."""

import calendar
import re
from datetime import date

from django.utils import timezone

ANO_MINIMO = 2000
ANO_MAXIMO = 2100
_FORMATO = re.compile(r"^(\d{4})-(\d{2})$")


def ler_mes(texto):
    """`"2026-12"` → `date(2026, 12, 1)`; `None` se o texto não for um mês válido."""
    if not isinstance(texto, str):
        return None
    encontrado = _FORMATO.match(texto.strip())
    if not encontrado:
        return None
    ano, mes = int(encontrado.group(1)), int(encontrado.group(2))
    if not (ANO_MINIMO <= ano <= ANO_MAXIMO and 1 <= mes <= 12):
        return None
    return date(ano, mes, 1)


def formatar_mes(dia):
    return f"{dia.year:04d}-{dia.month:02d}"


def primeiro_dia(dia):
    return dia.replace(day=1)


def ultimo_dia(mes):
    return mes.replace(day=calendar.monthrange(mes.year, mes.month)[1])


def mes_atual():
    return primeiro_dia(timezone.localdate())


def somar_meses(mes, quantidade):
    """Primeiro dia do mês `quantidade` meses depois (ou antes, se negativo)."""
    indice = mes.year * 12 + (mes.month - 1) + quantidade
    return date(indice // 12, indice % 12 + 1, 1)


def meses_entre(inicio, fim):
    """Quantos meses de `inicio` até `fim` (ambos primeiro dia do mês)."""
    return (fim.year - inicio.year) * 12 + (fim.month - inicio.month)


def dia_no_mes(dia, mes):
    """O dia `dia` dentro de `mes`; se o mês for mais curto, o último dia."""
    return mes.replace(day=min(dia, ultimo_dia(mes).day))


def data_no_mes(data, mes):
    """Mesmo dia de `data` dentro de `mes`; se o mês for mais curto, o último dia."""
    return dia_no_mes(data.day, mes)


def mes_da_requisicao(request):
    """Lê `?mes=AAAA-MM`. Sem o parâmetro, o mês atual. Inválido → `None`."""
    texto = request.query_params.get("mes")
    if texto is None or texto == "":
        return mes_atual()
    return ler_mes(texto)
