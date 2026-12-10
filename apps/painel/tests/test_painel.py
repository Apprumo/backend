from decimal import Decimal

from django.test import TestCase

from apps.financeiro.helpers.mes import formatar_mes, mes_atual
from apps.financeiro.tests.apoio import (
    API,
    cliente_autenticado,
    criar_cartao,
    criar_categoria,
    criar_despesa,
    criar_renda,
)

URL = f"{API}/painel/"


class TestePainel(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")
        self.mes = formatar_mes(mes_atual())

    def test_junta_os_numeros_do_mes(self):
        criar_renda(
            self.cliente, valor="3000.00", tipo="extra", mes_referencia=self.mes
        )
        categoria = criar_categoria(self.cliente)
        criar_despesa(self.cliente, categoria, valor="200.00", data=f"{self.mes}-01")
        criar_cartao(self.cliente)
        self.cliente.post(
            f"{API}/investimentos/",
            {
                "nome": "CDB",
                "tipo": "renda_fixa",
                "instituicao": "Banco X",
                "valor_aplicado": "500.00",
                "valor_atual": "500.00",
            },
            format="json",
        )
        dados = self.cliente.get(URL, {"mes": self.mes}).data
        resumo = dados["resumo"]
        self.assertEqual(Decimal(resumo["rendas"]), Decimal("3000.00"))
        self.assertEqual(Decimal(resumo["despesas"]), Decimal("200.00"))
        self.assertEqual(Decimal(resumo["investido"]), Decimal("500.00"))
        self.assertEqual(Decimal(resumo["saldo_previsto"]), Decimal("2300.00"))
        self.assertEqual(Decimal(resumo["amigos"]), Decimal("0.00"))
        self.assertIsInstance(resumo["rendas"], str)
        self.assertEqual(len(dados["seis_meses"]), 6)
        self.assertEqual(dados["seis_meses"][-1]["mes"], self.mes)
        self.assertEqual(Decimal(dados["seis_meses"][-1]["sobra"]), Decimal("2800.00"))
        self.assertEqual(len(dados["categorias"]), 1)
        self.assertEqual(len(dados["faturas"]), 1)
        self.assertEqual(
            Decimal(dados["carteira"]["totais"]["atual"]), Decimal("500.00")
        )

    def test_mes_invalido(self):
        self.assertEqual(self.cliente.get(URL, {"mes": "2026-13"}).status_code, 400)

    def test_exige_autenticacao(self):
        self.cliente.credentials()
        self.assertEqual(self.cliente.get(URL).status_code, 401)
