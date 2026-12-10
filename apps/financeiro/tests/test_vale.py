from decimal import Decimal

from django.test import TestCase

from apps.financeiro.helpers.categorias_padrao import CATEGORIAS_PADRAO
from apps.financeiro.tests.apoio import (
    API,
    cliente_autenticado,
    criar_categoria,
    criar_despesa,
    criar_renda,
)


class TesteCategoriasPadrao(TestCase):
    def test_conta_nova_ja_tem_as_categorias(self):
        cliente = cliente_autenticado("ana@exemplo.com", com_categorias_padrao=True)
        nomes = [
            c["nome"] for c in cliente.get(f"{API}/categorias/").data["categorias"]
        ]
        self.assertEqual(sorted(nomes), sorted(CATEGORIAS_PADRAO))


class TesteVale(TestCase):
    """VA/VR: saldo à parte; a reserva conta os gastos fixos pagos com o vale."""

    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")
        self.mercado = criar_categoria(self.cliente, "Mercado")
        criar_renda(
            self.cliente, valor="3000.00", tipo="fixa", mes_referencia="2099-05"
        )
        criar_renda(
            self.cliente,
            descricao="Vale alimentação",
            valor="800.00",
            tipo="fixa",
            mes_referencia="2099-05",
            no_vale=True,
        )

    def _resumo(self):
        return self.cliente.get(f"{API}/resumo-mes/", {"mes": "2099-05"}).data

    def test_despesa_no_vale_nao_mexe_no_saldo_da_conta(self):
        criada = criar_despesa(
            self.cliente,
            self.mercado,
            descricao="Feira",
            valor="300.00",
            forma_pagamento="vale",
            repeticao="fixa",
        )
        self.assertEqual(criada.status_code, 201)
        resumo = self._resumo()
        self.assertEqual(Decimal(resumo["total_rendas"]), Decimal("3000.00"))
        self.assertEqual(Decimal(resumo["total_despesas"]), Decimal("0.00"))
        self.assertEqual(Decimal(resumo["saldo_atual"]), Decimal("3000.00"))
        self.assertEqual(Decimal(resumo["vale"]["rendas"]), Decimal("800.00"))
        self.assertEqual(Decimal(resumo["vale"]["saldo"]), Decimal("500.00"))
        gastos = resumo["gastos_por_categoria"]
        self.assertEqual(Decimal(gastos[0]["total"]), Decimal("300.00"))
        lista = self.cliente.get(f"{API}/despesas/", {"mes": "2099-05"}).data
        self.assertEqual(lista["despesas"][0]["situacao"], "paga")

    def test_nao_marca_paga_nem_cartao_no_vale(self):
        id_ = criar_despesa(
            self.cliente, self.mercado, valor="50.00", forma_pagamento="vale"
        ).data["id"]
        resposta = self.cliente.post(
            f"{API}/despesas/{id_}/pagar/", {"mes": "2099-05"}, format="json"
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertIsNone(self.cliente.get(f"{API}/despesas/{id_}/").data["cartao"])

    def test_renda_no_vale_aparece_marcada(self):
        rendas = self.cliente.get(f"{API}/rendas/", {"mes": "2099-05"}).data["rendas"]
        self.assertEqual(sorted(r["no_vale"] for r in rendas), [False, True])
