"""Confirmar a importação: cada linha marcada vira lançamento (§13.3, §13.4).

As entradas vão primeiro (o aporte na carteira confere o saldo do mês). Linhas
que só conciliam marcam como paga o que já existia, sem duplicar.
"""

from datetime import date
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.amigos.helpers.amizades import amizades_aceitas
from apps.amigos.services.compartilhamento import compartilhar
from apps.amigos.services.divisao import ErroDivisao
from apps.cartoes.helpers.fatura import datas_da_fatura
from apps.cartoes.models import Cartao, PagamentoFatura
from apps.financeiro.enums.forma_pagamento import MINIMO_PARCELAS, FormaPagamento
from apps.financeiro.helpers.mes import primeiro_dia, somar_meses
from apps.financeiro.models import Categoria, Despesa, PagamentoDespesa, Renda
from apps.importacoes.models import SituacaoImportacao
from apps.investimentos.models import Investimento
from apps.investimentos.services.operacoes import ErroInvestimento
from apps.investimentos.services.operacoes import aportar as aportar_investimento
from apps.objetivos.enums.tipos import OrigemMovimentacao, StatusObjetivo
from apps.objetivos.models import Objetivo
from apps.objetivos.services.aportes import ErroObjetivo
from apps.objetivos.services.aportes import aportar as aportar_objetivo
from apps.objetivos.services.aportes import resgatar as resgatar_objetivo
from apps.parcelamentos.services.parcelas import ErroParcelas, gerar_parcelas

PRECISA_CATEGORIA = ("despesa", "compra", "estorno", "despesa_vale")
ORDEM = {"renda": 0, "renda_vale": 0, "concilia_renda": 0}


class ErroConfirmacao(Exception):
    def __init__(self, erros):
        super().__init__("Corrija as linhas indicadas antes de confirmar.")
        self.erros = erros


def _marcar_fatura_paga(cartao, mes, por):
    if not PagamentoFatura.objects.filter(cartao=cartao, mes_referencia=mes).exists():
        PagamentoFatura.objects.create(
            cartao=cartao, mes_referencia=mes, criado_por=por
        )


def _fatura_anterior(cartao, data):
    """A fatura paga numa data: a última que venceu até ela."""
    mes = primeiro_dia(data)
    if datas_da_fatura(cartao, mes)[1] > data:
        mes = somar_meses(mes, -1)
    return mes


def _categoria_por_nome(usuario, nome, por):
    """Categoria vinda da planilha: usa a que já existe ou cria (§13.4)."""
    nome = " ".join(nome.split())[:80]
    existente = Categoria.objects.filter(usuario=usuario, nome__iexact=nome).first()
    return existente or Categoria.objects.create(
        usuario=usuario, nome=nome, criado_por=por
    )


def _validar(usuario, linhas, tipo_importacao, por=None):
    categorias = {str(c.pk): c for c in Categoria.objects.filter(usuario=usuario)}
    ativos = {str(a.pk): a for a in Investimento.objects.filter(usuario=usuario)}
    objetivos = {
        str(o.pk): o
        for o in Objetivo.objects.filter(usuario=usuario, status=StatusObjetivo.ATIVO)
    }
    cartoes = {str(c.pk): c for c in Cartao.objects.filter(usuario=usuario)}
    erros = {}
    for linha in linhas:
        nome = linha.get("categoria_nome")
        if linha["vira"] in PRECISA_CATEGORIA and linha["categoria"] not in categorias:
            if nome:
                categoria = _categoria_por_nome(usuario, nome, por)
                categorias[str(categoria.pk)] = categoria
                linha["categoria"] = str(categoria.pk)
            else:
                erros[linha["indice"]] = "Escolha a categoria."
        if linha["vira"] == "investimento" and linha["investimento"] not in ativos:
            erros[linha["indice"]] = "Escolha o ativo da carteira."
        if (
            linha["vira"] in ("aporte_objetivo", "resgate_objetivo")
            and linha.get("objetivo") not in objetivos
        ):
            erros[linha["indice"]] = "Escolha o objetivo (caixinha)."
        # Planilha não tem cartão no nível da importação (J29): compra no cartão
        # exige escolher qual, diferente da fatura (já vem do cartão importado).
        if (
            linha["vira"] == "compra"
            and tipo_importacao == "planilha"
            and linha.get("cartao") not in cartoes
        ):
            erros[linha["indice"]] = "Escolha o cartão."
    if erros:
        raise ErroConfirmacao(erros)
    return categorias, ativos, objetivos, cartoes


def _despesa(importacao, linha, categoria, por, valor=None, forma=None, cartao=None, numero_parcelas=None):
    """Cria a despesa. Se vier com `numero_parcelas` (>= mínimo), gera as parcelas
    de verdade (§5) em vez de só lançar uma despesa "no cartão" avulsa (bug: compra
    parcelada importada não ia para as próximas faturas)."""
    fatura = importacao.tipo == "fatura"
    cartao_final = cartao if cartao is not None else (importacao.cartao if fatura else None)
    parcelada = bool(numero_parcelas) and numero_parcelas >= MINIMO_PARCELAS
    if forma is None:
        if parcelada:
            forma = FormaPagamento.PARCELADO
        elif fatura or cartao_final is not None:
            forma = FormaPagamento.CARTAO
        else:
            forma = FormaPagamento.A_VISTA
    despesa = Despesa.objects.create(
        usuario=importacao.usuario,
        categoria=categoria,
        descricao=linha["descricao"][:120],
        valor=valor if valor is not None else Decimal(linha["valor"]),
        forma_pagamento=forma,
        numero_parcelas=numero_parcelas if forma == FormaPagamento.PARCELADO else None,
        data=date.fromisoformat(linha["data"]),
        cartao=cartao_final,
        criado_por=por,
    )
    if forma == FormaPagamento.PARCELADO:
        with transaction.atomic():
            gerar_parcelas(despesa, por=por)
    return despesa


def _compartilhar(importacao, despesa, divisao, por):
    amizades = {str(a.pk): a for a in amizades_aceitas(importacao.usuario)}
    escolhidas = [amizades[i] for i in divisao["amigos"] if i in amizades]
    partes = {
        amizades[i].pk: Decimal(v)
        for i, v in (divisao.get("partes") or {}).items()
        if i in amizades
    }
    compartilhar(despesa, divisao["divisao"], escolhidas, partes, por=por)


def confirmar_importacao(importacao, por=None):
    """Cria os lançamentos. Devolve `(quantidade, compartilhadas)`."""
    usuario = importacao.usuario
    marcadas = sorted(
        (linha for linha in importacao.linhas if linha["selecionada"]),
        key=lambda linha: (ORDEM.get(linha["vira"], 1), linha["data"]),
    )
    categorias, ativos, objetivos, cartoes = _validar(usuario, marcadas, importacao.tipo, por)
    quantidade = 0
    compartilhadas = 0
    erros = {}
    for linha in marcadas:
        vira = linha["vira"]
        data = date.fromisoformat(linha["data"])
        valor = Decimal(linha["valor"])
        if vira == "ignorar":
            continue
        try:
            if vira in ("despesa", "compra", "despesa_vale"):
                categoria = categorias[linha["categoria"]]
                forma = FormaPagamento.VALE if vira == "despesa_vale" else None
                cartao_linha = cartoes.get(linha.get("cartao")) if vira == "compra" else None
                numero_parcelas = linha.get("numero_parcelas") if vira == "compra" else None
                despesa = _despesa(
                    importacao,
                    linha,
                    categoria,
                    por,
                    forma=forma,
                    cartao=cartao_linha,
                    numero_parcelas=numero_parcelas,
                )
                if linha.get("compartilhamento"):
                    _compartilhar(importacao, despesa, linha["compartilhamento"], por)
                    compartilhadas += 1
            elif vira == "estorno":
                _despesa(importacao, linha, categorias[linha["categoria"]], por, -valor)
            elif vira == "concilia_despesa":
                mes = primeiro_dia(data)
                conta = Despesa.objects.filter(
                    usuario=usuario, pk=linha["referencia"]
                ).first()
                if (
                    conta
                    and not PagamentoDespesa.objects.filter(
                        despesa=conta, mes_referencia=mes
                    ).exists()
                ):
                    PagamentoDespesa.objects.create(
                        despesa=conta, mes_referencia=mes, criado_por=por
                    )
            elif vira in ("renda", "renda_vale"):
                Renda.objects.create(
                    usuario=usuario,
                    descricao=linha["descricao"][:120],
                    valor=valor,
                    tipo="extra",
                    mes_referencia=primeiro_dia(data),
                    no_vale=vira == "renda_vale",
                    criado_por=por,
                )
            elif vira == "pagar_fatura":
                cartao = Cartao.objects.filter(
                    usuario=usuario, pk=linha["referencia"]
                ).first()
                if cartao:
                    _marcar_fatura_paga(
                        cartao, date.fromisoformat(linha["mes_referencia"]), por
                    )
            elif vira == "pagamento_fatura":
                _marcar_fatura_paga(
                    importacao.cartao, _fatura_anterior(importacao.cartao, data), por
                )
            elif vira == "investimento":
                aportar_investimento(ativos[linha["investimento"]], valor, data, True, por=por)
            elif vira == "aporte_objetivo":
                aportar_objetivo(
                    objetivos[linha["objetivo"]],
                    valor,
                    data,
                    por,
                    origem=OrigemMovimentacao.IMPORTACAO,
                )
            elif vira == "resgate_objetivo":
                resgatar_objetivo(objetivos[linha["objetivo"]], valor, data, por)
        except (ErroDivisao, ErroInvestimento, ErroObjetivo, ErroParcelas) as erro:
            erros[linha["indice"]] = str(erro)
            continue
        quantidade += 1
    if erros:
        raise ErroConfirmacao(erros)
    importacao.situacao = SituacaoImportacao.CONFIRMADA
    importacao.quantidade = quantidade
    importacao.confirmada_em = timezone.now()
    importacao.atualizado_por = por
    importacao.save()
    return quantidade, compartilhadas
