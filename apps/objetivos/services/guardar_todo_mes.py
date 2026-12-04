"""Guardar todo mês (§11.3). O Apprumo não movimenta dinheiro: só o confirmado vira
aporte. Pendente não é gravado e não entra em cálculo nenhum."""

from decimal import Decimal

from apps.financeiro.helpers.mes import dia_no_mes, formatar_mes
from apps.objetivos.enums.tipos import (
    OrigemMovimentacao,
    SituacaoConfirmacao,
    StatusObjetivo,
)
from apps.objetivos.models import ConfirmacaoGuardar, ItemPlanoGuardar, PlanoGuardar
from apps.objetivos.services.aportes import ErroObjetivo, aportar
from apps.objetivos.services.consultas import objetivos_detalhados

ZERO = Decimal("0.00")
DIA_PADRAO = 5


def plano_do_usuario(usuario):
    return PlanoGuardar.objects.filter(usuario=usuario).first()


def montar_plano(usuario):
    plano = plano_do_usuario(usuario)
    itens = []
    if plano is not None:
        itens = [
            {
                "objetivo": {"id": item.objetivo_id, "nome": item.objetivo.nome},
                "valor_planejado": item.valor_planejado,
            }
            for item in ItemPlanoGuardar.objects.filter(plano=plano).select_related(
                "objetivo"
            )
        ]
    return {
        "dia_lembrete": plano.dia_lembrete if plano else DIA_PADRAO,
        "itens": itens,
    }


def salvar_plano(usuario, dia_lembrete, itens, por=None):
    """Troca o plano: `itens` = `[(objetivo, valor)]`; valor zero tira o objetivo."""
    plano = plano_do_usuario(usuario)
    if plano is None:
        plano = PlanoGuardar.objects.create(
            usuario_id=getattr(usuario, "pk", usuario),
            dia_lembrete=dia_lembrete or DIA_PADRAO,
            criado_por=por,
        )
    elif dia_lembrete is not None:
        plano.dia_lembrete = dia_lembrete
        plano.atualizado_por = por
        plano.save(update_fields=["dia_lembrete", "atualizado_por"])
    if itens is None:
        return plano
    for item in ItemPlanoGuardar.objects.filter(plano=plano):
        item.excluir_logicamente(por=por)
    for objetivo, valor in itens:
        if valor > ZERO:
            ItemPlanoGuardar.objects.create(
                plano=plano,
                objetivo=objetivo,
                valor_planejado=valor,
                criado_por=por,
            )
    return plano


def confirmacoes_do_mes(usuario, mes, hoje=None):
    """Uma linha por objetivo do plano (pendente se ainda não respondida) e as já
    respondidas. Objetivo concluído sai do plano, a não ser que já tenha resposta."""
    plano = plano_do_usuario(usuario)
    dia = plano.dia_lembrete if plano else DIA_PADRAO
    respondidas = {
        c.objetivo_id: c
        for c in ConfirmacaoGuardar.objects.filter(
            objetivo__usuario=usuario,
            objetivo__excluido=False,
            mes_referencia=mes,
        ).select_related("objetivo")
    }
    itens = (
        list(ItemPlanoGuardar.objects.filter(plano=plano).select_related("objetivo"))
        if plano
        else []
    )
    concluidos = {
        d["id"]
        for d in objetivos_detalhados(usuario, hoje, [i.objetivo for i in itens])
        if d["status"] == StatusObjetivo.CONCLUIDO
    }
    linhas = []
    vistos = set()
    for item in itens:
        confirmacao = respondidas.get(item.objetivo_id)
        if confirmacao is None and item.objetivo_id in concluidos:
            continue
        linhas.append(_linha(item.objetivo, item.valor_planejado, confirmacao))
        vistos.add(item.objetivo_id)
    for objetivo_id, confirmacao in respondidas.items():
        if objetivo_id not in vistos:
            linhas.append(
                _linha(confirmacao.objetivo, confirmacao.valor_planejado, confirmacao)
            )
    return {
        "mes": formatar_mes(mes),
        "data_lembrete": dia_no_mes(dia, mes),
        "confirmacoes": linhas,
    }


def _linha(objetivo, valor_planejado, confirmacao):
    return {
        "objetivo": {"id": objetivo.pk, "nome": objetivo.nome},
        "valor_planejado": valor_planejado,
        "situacao": (
            confirmacao.situacao if confirmacao else SituacaoConfirmacao.PENDENTE
        ),
        "valor_enviado": confirmacao.valor_enviado if confirmacao else None,
    }


def confirmar(usuario, objetivo, mes, situacao, valor_enviado=None, por=None):
    """Responde (ou corrige) a confirmação do mês. Troca o aporte, se havia."""
    plano = plano_do_usuario(usuario)
    item = (
        ItemPlanoGuardar.objects.filter(plano=plano, objetivo=objetivo).first()
        if plano
        else None
    )
    anterior = ConfirmacaoGuardar.objects.filter(
        objetivo=objetivo, mes_referencia=mes
    ).first()
    valor_planejado = (
        item.valor_planejado
        if item
        else (anterior.valor_planejado if anterior else None)
    )
    if valor_planejado is None:
        raise ErroObjetivo("Este objetivo não está no guardar todo mês.")

    valor = None
    if situacao == SituacaoConfirmacao.CONFIRMADO:
        valor = valor_planejado
    elif situacao == SituacaoConfirmacao.OUTRO_VALOR:
        valor = valor_enviado

    devolver = ZERO
    if anterior is not None and anterior.movimentacao_id:
        devolver = anterior.movimentacao.valor

    movimentacao = None
    if valor is not None and valor > ZERO:
        dia = plano.dia_lembrete if plano else DIA_PADRAO
        movimentacao = aportar(
            objetivo,
            valor,
            data=dia_no_mes(dia, mes),
            por=por,
            origem=OrigemMovimentacao.GUARDAR_TODO_MES,
            devolver=devolver,
        )
    if anterior is not None:
        if anterior.movimentacao_id:
            anterior.movimentacao.excluir_logicamente(por=por)
        anterior.excluir_logicamente(por=por)
    return ConfirmacaoGuardar.objects.create(
        objetivo=objetivo,
        mes_referencia=mes,
        situacao=situacao,
        valor_planejado=valor_planejado,
        valor_enviado=valor,
        movimentacao=movimentacao,
        criado_por=por,
    )
