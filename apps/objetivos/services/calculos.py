"""Alvo, guardado, média mensal, progresso e previsão (§10.3, §10.5, §11.1).

Fórmulas em docs/calculos_financeiro.md § Objetivos. O front só exibe.
"""

from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal

from django.utils import timezone

from apps.financeiro.enums.repeticao import Repeticao
from apps.financeiro.helpers.mes import (
    formatar_mes,
    meses_entre,
    primeiro_dia,
    somar_meses,
)
from apps.financeiro.services.despesas_do_mes import despesas_do_mes
from apps.objetivos.enums.tipos import ModeloReserva, StatusObjetivo, TipoObjetivo

ZERO = Decimal("0.00")
CEM = Decimal("100")


def dinheiro(valor):
    return Decimal(valor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def gastos_fixos_atuais(usuario, hoje=None):
    """Soma das despesas fixas do mês corrente (§4.2), no valor do mês."""
    hoje = hoje or timezone.localdate()
    ocorrencias = despesas_do_mes(usuario, primeiro_dia(hoje), hoje)
    return dinheiro(
        sum(
            (o.valor for o in ocorrencias if o.despesa.repeticao == Repeticao.FIXA),
            ZERO,
        )
    )


def alvo_da_reserva(modelo, meses, valor_fixo, gastos_fixos):
    """3, 6 ou 12 meses de gastos fixos; no personalizado, o maior entre N meses e o
    valor fixo (pode usar só um dos dois)."""
    if modelo in (ModeloReserva.TRES, ModeloReserva.SEIS, ModeloReserva.DOZE):
        return dinheiro(gastos_fixos * int(modelo))
    candidatos = []
    if meses:
        candidatos.append(gastos_fixos * meses)
    if valor_fixo:
        candidatos.append(valor_fixo)
    return dinheiro(max(candidatos)) if candidatos else ZERO


def valor_alvo(objetivo, gastos_fixos):
    if objetivo.tipo == TipoObjetivo.RESERVA_EMERGENCIA and objetivo.modelo_reserva:
        return alvo_da_reserva(
            objetivo.modelo_reserva,
            objetivo.meses_reserva,
            objetivo.valor_fixo_reserva,
            gastos_fixos,
        )
    return dinheiro(objetivo.valor_alvo or ZERO)


def meses_restantes(data_alvo, hoje):
    """Do próximo mês até o mês alvo, inclusive. Sem data ou já passou: `None`."""
    if data_alvo is None:
        return None
    meses = meses_entre(primeiro_dia(hoje), data_alvo)
    return meses if meses > 0 else None


def media_mensal(alvo, guardado, data_alvo, hoje):
    meses = meses_restantes(data_alvo, hoje)
    if meses is None:
        return None
    falta = max(alvo - guardado, ZERO)
    return dinheiro(falta / meses)


def meses_para_terminar(falta, valor_por_mes):
    if falta <= ZERO:
        return 0
    if not valor_por_mes or valor_por_mes <= ZERO:
        return None
    return int((falta / valor_por_mes).to_integral_value(rounding=ROUND_CEILING))


def status_exibido(objetivo, alvo, guardado):
    """Concluído quando o guardado alcança o alvo (§10.5); senão, o gravado."""
    if alvo > ZERO and guardado >= alvo:
        return StatusObjetivo.CONCLUIDO
    if objetivo.status == StatusObjetivo.PAUSADO:
        return StatusObjetivo.PAUSADO
    return StatusObjetivo.ATIVO


def detalhar(objetivo, guardado, gastos_fixos, valor_planejado, hoje=None):
    """Tudo o que a tela mostra de um objetivo, já calculado."""
    hoje = hoje or timezone.localdate()
    alvo = valor_alvo(objetivo, gastos_fixos)
    falta = max(alvo - guardado, ZERO)
    progresso = (
        (guardado * CEM / alvo).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        if alvo > ZERO
        else Decimal("0.0")
    )
    media = media_mensal(alvo, guardado, objetivo.data_alvo, hoje)
    no_ritmo = meses_para_terminar(falta, valor_planejado)
    if falta <= ZERO:
        previsao = None
    elif no_ritmo is not None:
        previsao = formatar_mes(somar_meses(primeiro_dia(hoje), no_ritmo))
    elif objetivo.data_alvo is not None:
        previsao = formatar_mes(objetivo.data_alvo)
    else:
        previsao = None
    return {
        "id": objetivo.pk,
        "nome": objetivo.nome,
        "tipo": objetivo.tipo,
        "descricao": objetivo.descricao,
        "valor_alvo": alvo,
        "data_alvo": objetivo.data_alvo,
        "modelo_reserva": objetivo.modelo_reserva,
        "meses_reserva": objetivo.meses_reserva,
        "valor_fixo_reserva": objetivo.valor_fixo_reserva,
        "status": status_exibido(objetivo, alvo, guardado),
        "guardado": dinheiro(guardado),
        "falta": dinheiro(falta),
        "progresso": min(progresso, Decimal("100.0")),
        "media_mensal": media,
        "meses_restantes": meses_restantes(objetivo.data_alvo, hoje),
        "valor_planejado_mes": valor_planejado,
        "previsao_conclusao": previsao,
        "criado_em": objetivo.criado_em,
    }
