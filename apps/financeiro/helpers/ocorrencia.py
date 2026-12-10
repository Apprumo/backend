from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from apps.financeiro.enums.situacao_despesa import SituacaoDespesa


@dataclass(frozen=True)
class OcorrenciaDespesa:
    """Uma despesa num mês: o valor que conta naquele mês e a situação calculada.

    No parcelado, `valor` é o da parcela do mês e `parcela_numero` diz qual é.
    No cartão, `data_no_mes` é o vencimento da fatura. Compartilhada: ver
    `apps/amigos/services/compartilhamento.py`.
    """

    despesa: object
    mes: date
    data_no_mes: date
    situacao: str
    valor: Decimal
    parcela_numero: int | None = None
    mes_fatura: date | None = None
    # Compartilhada (§7.4): `valor` é a parte que conta; `valor_cheio`, o do mês.
    valor_cheio: Decimal | None = None
    compartilhamento: dict | None = None
    # Parte do usuário numa despesa lançada por um amigo.
    de_amigo: bool = False

    @property
    def paga(self):
        return self.situacao == SituacaoDespesa.PAGA
