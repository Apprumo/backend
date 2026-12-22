"""Números de todos os quadros do início num pedido só (§14.5).

Cada número vem do serviço dono dele; aqui só se junta. O layout (quais quadros,
ordem, tamanho, tipo) é a preferência do painel (`/auth/usuario/painel/`).
"""

from decimal import Decimal

from django.utils import timezone

from apps.amigos.services.consultas import montar_amigos
from apps.cartoes.models import Cartao
from apps.cartoes.services.fatura import montar_fatura
from apps.financeiro.helpers.mes import formatar_mes, somar_meses
from apps.financeiro.services.resumo_mes import calcular_resumo
from apps.investimentos.services.carteira import demonstrativo
from apps.objetivos.services.consultas import objetivos_detalhados
from apps.parcelamentos.services.parcelas import parcelas_nao_pagas

ZERO = Decimal("0.00")
MESES_DO_GRAFICO = 6


def _faturas(usuario, mes, hoje):
    linhas = []
    for cartao in Cartao.objects.filter(usuario=usuario).order_by("nome"):
        fatura = montar_fatura(cartao, mes, hoje)
        linhas.append(
            {
                "cartao": {"id": cartao.pk, "nome": cartao.nome},
                "total": fatura["total"],
                "situacao": fatura["situacao"],
                "data_vencimento": fatura["data_vencimento"],
            }
        )
    return linhas


def _seis_meses(usuario, mes, hoje, parcelas_pre_carregadas):
    linhas = []
    for atras in range(MESES_DO_GRAFICO - 1, -1, -1):
        referencia = somar_meses(mes, -atras)
        resumo = calcular_resumo(usuario, referencia, hoje, parcelas_pre_carregadas)
        linhas.append(
            {
                "mes": formatar_mes(referencia),
                "rendas": resumo["total_rendas"],
                "despesas": resumo["total_despesas"],
                "sobra": resumo["total_rendas"] - resumo["total_despesas"],
            }
        )
    return linhas


def _objetivos(usuario, hoje):
    return [
        {
            "id": o["id"],
            "nome": o["nome"],
            "tipo": o["tipo"],
            "status": o["status"],
            "guardado": o["guardado"],
            "valor_alvo": o["valor_alvo"],
            "progresso": o["progresso"],
        }
        for o in objetivos_detalhados(usuario, hoje)
    ]


def montar_painel(usuario, mes, hoje=None):
    hoje = hoje or timezone.localdate()
    # Buscadas uma vez só e repassadas: `calcular_resumo` é chamado 7 vezes aqui
    # (o mês atual + os 6 do gráfico) e todas precisam do mesmo universo de
    # parcelas não pagas do usuário — sem isso seriam 7 consultas idênticas.
    parcelas_pre_carregadas = parcelas_nao_pagas(usuario)
    resumo = calcular_resumo(usuario, mes, hoje, parcelas_pre_carregadas)
    faturas = _faturas(usuario, mes, hoje)
    carteira = demonstrativo(usuario)
    amigos = montar_amigos(usuario, hoje)
    return {
        "mes": formatar_mes(mes),
        "resumo": {
            "rendas": resumo["total_rendas"],
            "despesas": resumo["total_despesas"],
            "pagas": resumo["despesas_pagas"],
            "a_pagar": resumo["despesas_a_pagar"],
            "guardado": resumo["guardado_no_mes"],
            "investido": resumo["investido_no_mes"],
            "saldo_atual": resumo["saldo_atual"],
            "saldo_previsto": resumo["saldo_previsto"],
            "faturas": sum((f["total"] for f in faturas), ZERO),
            "amigos": amigos["resumo"]["te_devem"],
            "vale": resumo["vale"],
        },
        "categorias": resumo["gastos_por_categoria"],
        "proximas": resumo["proximas_a_pagar"],
        "seis_meses": _seis_meses(usuario, mes, hoje, parcelas_pre_carregadas),
        "objetivos": _objetivos(usuario, hoje),
        "carteira": {
            "totais": carteira["totais"],
            "distribuicao": carteira["distribuicao"],
        },
        "faturas": faturas,
        "amigos": {
            "resumo": amigos["resumo"],
            "amigos": [
                {
                    "id": a["id"],
                    "nome": a["nome"],
                    "te_deve": a["te_deve"],
                    "voce_deve": a["voce_deve"],
                    "aguardando": a["aguardando"],
                }
                for a in amigos["amigos"]
            ],
        },
    }
