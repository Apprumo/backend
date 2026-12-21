"""Despesa compartilhada: gravar a divisão e ajustar as despesas do mês (§7.2–§7.4).

- Quem lançou: com a parte do amigo reconhecida, só a própria parte conta; enquanto
  aguarda (ou se não foi reconhecida), conta inteira.
- O amigo: a parte reconhecida entra nas despesas dele, a pagar ao amigo, nos mesmos
  meses da despesa. Fica paga conforme os acertos (da mais antiga para a mais nova).
"""

from dataclasses import dataclass, replace
from decimal import Decimal

from django.utils import timezone

from apps.amigos.enums.tipos import SituacaoParticipacao
from apps.amigos.helpers.amizades import pessoa
from apps.amigos.models import Compartilhamento, Participacao
from apps.amigos.services.divisao import calcular_partes
from apps.amigos.services.meses import meses_da_despesa, parte_no_mes
from apps.financeiro.enums.forma_pagamento import FormaPagamento
from apps.financeiro.enums.situacao_despesa import SituacaoDespesa
from apps.financeiro.helpers.ocorrencia import OcorrenciaDespesa
from apps.notificacoes.enums.tipos import TipoNotificacao
from apps.notificacoes.services import notificar

ZERO = Decimal("0.00")
ROTA_AMIGOS = "/amigos"
ATIVAS = (SituacaoParticipacao.AGUARDANDO, SituacaoParticipacao.RECONHECIDA)


def compartilhamento_da(despesa):
    return (
        Compartilhamento.objects.filter(despesa=despesa)
        .prefetch_related("participacoes")
        .first()
    )


def _participacoes(compartilhamento):
    return list(
        Participacao.objects.filter(compartilhamento=compartilhamento)
        .select_related("participante", "amizade", "amizade__solicitante")
        .select_related("amizade__convidado")
    )


def compartilhar(despesa, divisao, amizades, partes_informadas=None, por=None):
    """Grava (ou refaz) a divisão. Todos voltam a "aguardando reconhecer" (§7.4)."""
    resultado = calcular_partes(
        despesa.valor,
        divisao,
        despesa.usuario,
        amizades,
        partes_informadas,
        despesa.data,
        despesa.forma_pagamento,
    )
    compartilhamento = compartilhamento_da(despesa)
    acertado = {}
    if compartilhamento is None:
        compartilhamento = Compartilhamento.objects.create(
            despesa=despesa, divisao=divisao, criado_por=por
        )
    else:
        compartilhamento.divisao = divisao
        compartilhamento.atualizado_por = por
        compartilhamento.save()
        for antiga in _participacoes(compartilhamento):
            acertado[antiga.participante_id] = antiga.valor_acertado
            antiga.excluir_logicamente(por=por)
    for parte in resultado["partes"]:
        Participacao.objects.create(
            compartilhamento=compartilhamento,
            amizade=parte["amizade"],
            participante=parte["participante"],
            valor_parte=parte["valor"],
            percentual=parte["percentual"],
            valor_acertado=acertado.get(parte["participante"].pk, ZERO),
            criado_por=por,
        )
        # Cada reenvio volta a "aguardando reconhecer" (§7.4): o amigo é avisado de novo.
        notificar(
            parte["participante"],
            TipoNotificacao.DESPESA_COMPARTILHADA,
            f"{despesa.usuario.nome} compartilhou uma despesa com você: {despesa.descricao}.",
            rota=ROTA_AMIGOS,
        )
    return compartilhamento


def refazer(despesa, por=None):
    """Valor, data ou forma mudaram: recalcula com a mesma divisão e amigos."""
    compartilhamento = compartilhamento_da(despesa)
    if compartilhamento is None:
        return None
    participacoes = [
        p for p in _participacoes(compartilhamento) if p.situacao in ATIVAS
    ]
    if not participacoes:
        return None
    partes = {p.amizade_id: p.valor_parte for p in participacoes}
    return compartilhar(
        despesa,
        compartilhamento.divisao,
        [p.amizade for p in participacoes],
        partes,
        por,
    )


def descompartilhar(despesa, por=None):
    compartilhamento = compartilhamento_da(despesa)
    if compartilhamento is None:
        return
    for participacao in _participacoes(compartilhamento):
        participacao.excluir_logicamente(por=por)
    compartilhamento.excluir_logicamente(por=por)


def resumo(despesa, usuario=None):
    """O que a tela mostra do compartilhamento de uma despesa de quem lançou."""
    compartilhamento = compartilhamento_da(despesa)
    if compartilhamento is None:
        return None
    participacoes = _participacoes(compartilhamento)
    if not participacoes:
        return None
    soma = sum((p.valor_parte for p in participacoes), ZERO)
    return {
        "divisao": compartilhamento.divisao,
        "sua_parte": despesa.valor - soma,
        "participantes": [
            {
                "amigo": {"id": p.amizade_id, **pessoa(p.participante)},
                "valor_parte": p.valor_parte,
                "percentual": p.percentual,
                "situacao": p.situacao,
                "respondido_em": p.respondido_em,
            }
            for p in participacoes
        ],
    }


# ---- Despesas do mês ----


@dataclass(frozen=True)
class ParteDeAmigo:
    """A parte do usuário numa despesa de um amigo, vista como despesa dele."""

    pk: object
    descricao: str
    categoria: object
    valor: Decimal
    repeticao: str
    data: object
    numero_parcelas: int | None
    criado_em: object
    observacao: str = ""
    forma_pagamento: str = FormaPagamento.CONTA_A_PAGAR
    cartao: object = None
    encerrada_em: object = None

    @property
    def id(self):
        return self.pk


def _etiqueta(compartilhamento, participacoes, lancado_por=None):
    return {
        "divisao": compartilhamento.divisao,
        "lancado_por": lancado_por,
        "participantes": [
            {"nome": p.participante.nome, "situacao": p.situacao} for p in participacoes
        ],
    }


def aplicar_nas_ocorrencias(usuario, mes, hoje, ocorrencias):
    """Ajusta as de quem lançou e junta as partes do usuário em despesas de amigos."""
    ids = [o.despesa.pk for o in ocorrencias]
    compartilhamentos = {
        c.despesa_id: c for c in Compartilhamento.objects.filter(despesa__in=ids)
    }
    participacoes = {}
    if compartilhamentos:
        for p in (
            Participacao.objects.filter(
                compartilhamento__in=list(compartilhamentos.values())
            )
            .select_related("participante")
            .exclude(situacao=SituacaoParticipacao.CANCELADA)
        ):
            participacoes.setdefault(p.compartilhamento_id, []).append(p)
    resultado = []
    for ocorrencia in ocorrencias:
        compartilhamento = compartilhamentos.get(ocorrencia.despesa.pk)
        lista = participacoes.get(compartilhamento.pk, []) if compartilhamento else []
        if not lista:
            resultado.append(ocorrencia)
            continue
        dos_amigos = sum(
            (
                parte_no_mes(p.valor_parte, ocorrencia.valor, ocorrencia.despesa.valor)
                for p in lista
                if p.situacao == SituacaoParticipacao.RECONHECIDA
            ),
            ZERO,
        )
        resultado.append(
            replace(
                ocorrencia,
                valor=max(ocorrencia.valor - dos_amigos, ZERO),
                valor_cheio=ocorrencia.valor,
                compartilhamento=_etiqueta(compartilhamento, lista),
            )
        )
    resultado.extend(partes_no_mes(usuario, mes, hoje))
    return resultado


def partes_reconhecidas(ocorrencias):
    """Soma das partes reconhecidas dos amigos nessas ocorrências (o "de amigos")."""
    por_despesa = {}
    for p in Participacao.objects.filter(
        compartilhamento__despesa__in=[o.despesa.pk for o in ocorrencias],
        compartilhamento__excluido=False,
        situacao=SituacaoParticipacao.RECONHECIDA,
    ).select_related("compartilhamento"):
        por_despesa.setdefault(p.compartilhamento.despesa_id, []).append(p)
    return sum(
        (
            parte_no_mes(p.valor_parte, o.valor, o.despesa.valor)
            for o in ocorrencias
            for p in por_despesa.get(o.despesa.pk, [])
        ),
        ZERO,
    )


def partes_no_mes(usuario, mes, hoje=None):
    """Partes reconhecidas do usuário em despesas de amigos que valem no mês."""
    hoje = hoje or timezone.localdate()
    participacoes = Participacao.objects.filter(
        participante=usuario,
        situacao=SituacaoParticipacao.RECONHECIDA,
        compartilhamento__excluido=False,
        compartilhamento__despesa__excluido=False,
    ).select_related(
        "compartilhamento",
        "compartilhamento__despesa",
        "compartilhamento__despesa__usuario",
        "compartilhamento__despesa__cartao",
        "categoria_participante",
    )
    linhas = []
    for p in participacoes:
        despesa = p.compartilhamento.despesa
        acumulado = ZERO
        for mes_da_linha, valor_do_mes, data in meses_da_despesa(despesa, mes):
            parte = parte_no_mes(p.valor_parte, valor_do_mes, despesa.valor)
            acumulado += parte
            if mes_da_linha != mes:
                continue
            paga = acumulado <= p.valor_acertado
            proxy = ParteDeAmigo(
                pk=p.pk,
                descricao=despesa.descricao,
                categoria=p.categoria_participante,
                valor=p.valor_parte,
                repeticao=despesa.repeticao,
                data=despesa.data,
                numero_parcelas=despesa.numero_parcelas,
                criado_em=p.criado_em,
                observacao=f"Parte sua na despesa de {despesa.usuario.nome}",
            )
            linhas.append(
                OcorrenciaDespesa(
                    despesa=proxy,
                    mes=mes,
                    data_no_mes=data,
                    situacao=SituacaoDespesa.PAGA if paga else SituacaoDespesa.A_PAGAR,
                    valor=parte,
                    valor_cheio=valor_do_mes,
                    compartilhamento={
                        "divisao": p.compartilhamento.divisao,
                        "lancado_por": despesa.usuario.nome,
                        "participantes": [],
                    },
                    de_amigo=True,
                )
            )
    return linhas


__all__ = [
    "aplicar_nas_ocorrencias",
    "compartilhar",
    "descompartilhar",
    "partes_no_mes",
    "partes_reconhecidas",
    "refazer",
    "resumo",
]
