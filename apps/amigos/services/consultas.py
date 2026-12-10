"""Listas da tela de amigos (J26). Números de `saldos.py`; aqui só se monta."""

from decimal import Decimal

from django.utils import timezone

from apps.amigos.enums.tipos import SituacaoAmizade, SituacaoParticipacao
from apps.amigos.helpers.amizades import (
    amizades_aceitas,
    convites_recebidos,
    outro_lado,
    pessoa,
)
from apps.amigos.models import Acerto, Amizade, Participacao
from apps.amigos.services.saldos import devido, saldo_entre
from apps.financeiro.models import Categoria

ZERO = Decimal("0.00")


def _ativas():
    return {
        "compartilhamento__excluido": False,
        "compartilhamento__despesa__excluido": False,
    }


def pedidos_recebidos(usuario):
    """Partes aguardando o usuário reconhecer, de amizades aceitas."""
    return (
        Participacao.objects.filter(
            participante=usuario,
            situacao=SituacaoParticipacao.AGUARDANDO,
            amizade__situacao=SituacaoAmizade.ACEITA,
            **_ativas(),
        )
        .select_related(
            "compartilhamento",
            "compartilhamento__despesa",
            "compartilhamento__despesa__usuario",
            "compartilhamento__despesa__categoria",
        )
        .order_by("criado_em")
    )


def pedidos_enviados(usuario):
    """Partes das despesas do usuário que os amigos ainda não responderam."""
    return (
        Participacao.objects.filter(
            compartilhamento__despesa__usuario=usuario,
            situacao=SituacaoParticipacao.AGUARDANDO,
            **_ativas(),
        )
        .select_related("participante", "compartilhamento__despesa")
        .order_by("criado_em")
    )


def _despesa(despesa):
    return {
        "id": despesa.pk,
        "descricao": despesa.descricao,
        "data": despesa.data,
        "valor": despesa.valor,
        "forma_pagamento": despesa.forma_pagamento,
        "repeticao": despesa.repeticao,
        "numero_parcelas": despesa.numero_parcelas,
    }


def montar_recebidos(usuario):
    categorias = {c.nome.lower(): c for c in Categoria.objects.filter(usuario=usuario)}
    linhas = []
    for p in pedidos_recebidos(usuario):
        despesa = p.compartilhamento.despesa
        sugerida = categorias.get(despesa.categoria.nome.lower())
        dados = _despesa(despesa)
        dados.pop("id")
        linhas.append(
            {
                "id": p.pk,
                "de": pessoa(despesa.usuario),
                "despesa": dados,
                "divisao": p.compartilhamento.divisao,
                "sua_parte": p.valor_parte,
                "percentual": p.percentual,
                "categoria_sugerida": (
                    {"id": sugerida.pk, "nome": sugerida.nome} if sugerida else None
                ),
                "lembrete_enviado_em": p.lembrete_enviado_em,
            }
        )
    return linhas


def montar_enviados(usuario):
    return [
        {
            "id": p.pk,
            "para": pessoa(p.participante),
            "despesa": _despesa(p.compartilhamento.despesa),
            "parte": p.valor_parte,
            "lembrete_enviado_em": p.lembrete_enviado_em,
        }
        for p in pedidos_enviados(usuario)
    ]


def montar_amigos(usuario, hoje=None):
    hoje = hoje or timezone.localdate()
    amigos = []
    totais = {"te_devem": ZERO, "voce_deve": ZERO, "aguardando": ZERO}
    for amizade in amizades_aceitas(usuario):
        outro = outro_lado(amizade, usuario)
        saldo = saldo_entre(usuario, outro, hoje)
        totais["te_devem"] += saldo["te_deve"]
        totais["voce_deve"] += saldo["voce_deve"]
        totais["aguardando"] += saldo["aguardando"]
        amigos.append({"id": amizade.pk, **pessoa(outro), **saldo})
    enviados = Amizade.objects.filter(
        solicitante=usuario, situacao=SituacaoAmizade.PENDENTE
    ).order_by("criado_em")
    return {
        "resumo": {
            **totais,
            "para_responder": pedidos_recebidos(usuario).count(),
        },
        "amigos": amigos,
        "convites_enviados": [
            {"id": c.pk, "email": c.email_convidado, "criado_em": c.criado_em}
            for c in enviados
        ],
        "convites_recebidos": [
            {"id": c.pk, **pessoa(c.solicitante), "criado_em": c.criado_em}
            for c in convites_recebidos(usuario)
        ],
    }


def despesas_com(amizade, usuario, hoje=None):
    """O que os dois dividiram e os acertos, do ponto de vista de `usuario`."""
    hoje = hoje or timezone.localdate()
    outro = outro_lado(amizade, usuario)
    linhas = []
    pares = (
        ("voce", usuario, outro),
        ("amigo", outro, usuario),
    )
    for quem, lancou, participante in pares:
        for p in (
            Participacao.objects.filter(
                compartilhamento__despesa__usuario=lancou,
                participante=participante,
                **_ativas(),
            )
            .exclude(situacao=SituacaoParticipacao.CANCELADA)
            .select_related("compartilhamento__despesa")
        ):
            despesa = p.compartilhamento.despesa
            linhas.append(
                {
                    "id": despesa.pk if quem == "voce" else p.pk,
                    "quem_lancou": quem,
                    "descricao": despesa.descricao,
                    "data": despesa.data,
                    "valor_total": despesa.valor,
                    "parte": p.valor_parte,
                    "divisao": p.compartilhamento.divisao,
                    "situacao": p.situacao,
                    "devido": (
                        devido(p, hoje)
                        if p.situacao == SituacaoParticipacao.RECONHECIDA
                        else ZERO
                    ),
                }
            )
    linhas.sort(key=lambda linha: linha["data"], reverse=True)
    acertos = Acerto.objects.filter(amizade=amizade)
    return {
        "amigo": {"id": amizade.pk, **pessoa(outro)},
        **saldo_entre(usuario, outro, hoje),
        "despesas": linhas,
        "acertos": [
            {
                "id": a.pk,
                "valor": a.valor,
                "data": a.data,
                "quem_recebeu": "voce" if a.credor_id == usuario.pk else "amigo",
            }
            for a in acertos
        ],
    }
