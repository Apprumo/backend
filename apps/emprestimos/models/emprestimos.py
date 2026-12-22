from django.conf import settings
from django.db import models

from apps.comum.models.padrao import ModeloPadrao
from apps.emprestimos.enums.tipos import TipoEmprestimo


class Emprestimo(ModeloPadrao):
    """Dinheiro emprestado a alguém (concedido) ou tomado de alguém (tomado).

    A contraparte é uma amizade aceita (`apps.amigos`) ou, se a pessoa não usa o
    Apprumo, só um nome livre em `nome_contato` — um dos dois, nunca os dois
    vazios (validado no serializer, não aqui).

    Situação (em aberto, parcial, quitado) é sempre calculada a partir das
    devoluções (`services/status.py`), nunca gravada. `finalizado` é a única
    decisão manual: encerra o empréstimo sem quitação total, tirando-o dos
    cálculos de "a receber" / "a pagar", mas mantendo o histórico.
    """

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="emprestimos",
    )
    tipo = models.CharField(max_length=10, choices=TipoEmprestimo.choices)
    amizade = models.ForeignKey(
        "amigos.Amizade",
        on_delete=models.PROTECT,
        related_name="emprestimos",
        null=True,
        blank=True,
    )
    nome_contato = models.CharField(max_length=80, blank=True, default="")
    valor_total = models.DecimalField(max_digits=14, decimal_places=2)
    data = models.DateField()
    data_prevista_devolucao = models.DateField(null=True, blank=True)
    observacao = models.TextField(blank=True, default="")
    finalizado = models.BooleanField(default=False)
    finalizado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "empréstimo"
        verbose_name_plural = "empréstimos"
        ordering = ["-data", "-criado_em"]

    def __str__(self):
        return f"{self.get_tipo_display()} de {self.valor_total}"
