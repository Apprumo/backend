"""Geração, situação e pagamento das parcelas (§5, docs/calculos_financeiro.md)."""

from decimal import ROUND_DOWN, Decimal

from django.utils import timezone

from apps.cartoes.helpers.fatura import datas_da_fatura, mes_da_fatura
from apps.cartoes.helpers.pagamentos import faturas_pagas
from apps.financeiro.helpers.mes import somar_meses
from apps.parcelamentos.enums.situacao_parcela import SituacaoParcela
from apps.parcelamentos.models import Parcela

CENTAVO = Decimal("0.01")
ZERO = Decimal("0.00")


class ErroParcelas(Exception):
    """Mudança que não fecha com as parcelas já pagas. A mensagem vai para o usuário."""


def dividir(total, quantidade):
    """`truncar(total / n)` em cada parcela; a última fica com a diferença."""
    parcela = (Decimal(total) / quantidade).quantize(CENTAVO, rounding=ROUND_DOWN)
    ultima = Decimal(total) - parcela * (quantidade - 1)
    return [parcela] * (quantidade - 1) + [ultima]


def parcelas_ativas(despesa):
    return list(Parcela.objects.filter(despesa=despesa).order_by("numero"))


def tem_parcela_paga(despesa):
    return Parcela.objects.filter(despesa=despesa, paga=True).exists()


def gerar_parcelas(despesa, por=None):
    """Cria as parcelas (ou regera as não pagas) a partir do total e do número.

    As pagas ficam como estão; o que falta pagar é dividido nas parcelas restantes.
    Chame dentro de `transaction.atomic()`.
    """
    existentes = parcelas_ativas(despesa)
    pagas = [p for p in existentes if p.paga]
    quantidade = despesa.numero_parcelas
    if len(pagas) > quantidade:
        raise ErroParcelas(
            f"Já há {len(pagas)} parcelas pagas. "
            "O número de parcelas não pode ser menor."
        )
    restante = despesa.valor - sum((p.valor for p in pagas), ZERO)
    faltam = quantidade - len(pagas)
    if restante < ZERO or (faltam == 0 and restante != ZERO):
        raise ErroParcelas("O valor total não fecha com as parcelas já pagas.")
    for parcela in existentes:
        if not parcela.paga:
            parcela.excluir_logicamente(por=por)
    if faltam == 0:
        return
    for indice, valor in enumerate(dividir(restante, faltam), start=len(pagas) + 1):
        Parcela.objects.create(
            despesa=despesa, numero=indice, valor=valor, criado_por=por
        )


def remover_parcelas(despesa, por=None):
    for parcela in parcelas_ativas(despesa):
        parcela.excluir_logicamente(por=por)


def mes_da_parcela(despesa, numero):
    return somar_meses(mes_da_fatura(despesa.cartao, despesa.data), numero - 1)


def detalhar_parcelas(despesa, hoje=None):
    """Situação de cada parcela (§5.3) e os totais pagos e em aberto."""
    hoje = hoje or timezone.localdate()
    parcelas = parcelas_ativas(despesa)
    pagas_na_fatura = faturas_pagas({despesa.cartao_id})
    linhas = []
    proxima_marcada = False
    ja_pago = ZERO
    for parcela in parcelas:
        mes = mes_da_parcela(despesa, parcela.numero)
        _, vencimento = datas_da_fatura(despesa.cartao, mes)
        paga = parcela.paga or (despesa.cartao_id, mes) in pagas_na_fatura
        if paga:
            situacao = SituacaoParcela.PAGA
            ja_pago += parcela.valor
        elif vencimento < hoje:
            situacao = SituacaoParcela.ATRASADA
        elif not proxima_marcada:
            situacao = SituacaoParcela.PROXIMA
            proxima_marcada = True
        else:
            situacao = SituacaoParcela.FUTURA
        linhas.append(
            {
                "id": parcela.pk,
                "numero": parcela.numero,
                "valor": parcela.valor,
                "mes_fatura": mes,
                "vencimento": vencimento,
                "situacao": situacao,
                "paga_em": parcela.paga_em,
            }
        )
    return {
        "despesa": {
            "id": despesa.pk,
            "descricao": despesa.descricao,
            "valor_total": despesa.valor,
            "numero_parcelas": despesa.numero_parcelas,
            "data": despesa.data,
            "cartao": {"id": despesa.cartao_id, "nome": despesa.cartao.nome},
        },
        "pagas": sum(
            1 for linha in linhas if linha["situacao"] == SituacaoParcela.PAGA
        ),
        "ja_pago": ja_pago,
        "falta_pagar": despesa.valor - ja_pago,
        "parcelas": linhas,
    }


def primeira_em_aberto(despesa):
    """A primeira parcela que não está paga (nem sozinha, nem pela fatura)."""
    pagas_na_fatura = faturas_pagas({despesa.cartao_id})
    for parcela in parcelas_ativas(despesa):
        mes = mes_da_parcela(despesa, parcela.numero)
        if not parcela.paga and (despesa.cartao_id, mes) not in pagas_na_fatura:
            return parcela
    return None


def ultima_paga(despesa):
    """A última parcela marcada como paga sozinha (para desfazer)."""
    return (
        Parcela.objects.filter(despesa=despesa, paga=True).order_by("-numero").first()
    )


def parcelas_nao_pagas(usuario):
    """Parcelas não pagas do usuário, com a despesa e o cartão já juntos.

    Não depende do mês: quem vai chamar `parcelas_futuras_em_aberto` para vários
    meses do mesmo usuário (painel, "seis meses") busca essa lista uma vez só e
    repassa, em vez de repetir a mesma consulta a cada mês.
    """
    return list(
        Parcela.objects.filter(
            despesa__usuario=usuario,
            despesa__excluido=False,
            paga=False,
        ).select_related("despesa", "despesa__cartao")
    )


def parcelas_futuras_em_aberto(usuario, depois_de, parcelas_pre_carregadas=None):
    """Soma das parcelas não pagas de faturas posteriores ao mês `depois_de`."""
    lista = (
        parcelas_nao_pagas(usuario)
        if parcelas_pre_carregadas is None
        else parcelas_pre_carregadas
    )
    pagas_na_fatura = faturas_pagas({p.despesa.cartao_id for p in lista})
    total = ZERO
    for parcela in lista:
        if parcela.despesa.cartao is None:
            continue
        mes = mes_da_parcela(parcela.despesa, parcela.numero)
        if mes > depois_de and (parcela.despesa.cartao_id, mes) not in pagas_na_fatura:
            total += parcela.valor
    return total
