from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from django.test import SimpleTestCase, TestCase

from apps.cartoes.helpers.fatura import datas_da_fatura, mes_da_fatura
from apps.financeiro.tests.apoio import (
    API,
    cliente_autenticado,
    criar_cartao,
    criar_categoria,
    criar_despesa,
)


class TesteDatasDaFatura(SimpleTestCase):
    def test_vence_no_mesmo_mes(self):
        cartao = SimpleNamespace(dia_fechamento=5, dia_vencimento=12)
        self.assertEqual(mes_da_fatura(cartao, date(2099, 5, 5)), date(2099, 5, 1))
        self.assertEqual(mes_da_fatura(cartao, date(2099, 5, 6)), date(2099, 6, 1))
        self.assertEqual(
            datas_da_fatura(cartao, date(2099, 5, 1)),
            (date(2099, 5, 5), date(2099, 5, 12)),
        )

    def test_vence_no_mes_seguinte(self):
        cartao = SimpleNamespace(dia_fechamento=25, dia_vencimento=5)
        self.assertEqual(mes_da_fatura(cartao, date(2099, 5, 20)), date(2099, 6, 1))
        self.assertEqual(mes_da_fatura(cartao, date(2099, 5, 26)), date(2099, 7, 1))
        self.assertEqual(
            datas_da_fatura(cartao, date(2099, 6, 1)),
            (date(2099, 5, 25), date(2099, 6, 5)),
        )

    def test_dia_maior_que_o_mes_usa_o_ultimo_dia(self):
        cartao = SimpleNamespace(dia_fechamento=31, dia_vencimento=10)
        self.assertEqual(
            datas_da_fatura(cartao, date(2099, 3, 1)),
            (date(2099, 2, 28), date(2099, 3, 10)),
        )


class TesteFatura(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")
        self.categoria = criar_categoria(self.cliente)
        self.cartao = criar_cartao(self.cliente).data["id"]

    def _no_cartao(self, data, valor):
        return criar_despesa(
            self.cliente,
            self.categoria,
            forma_pagamento="cartao",
            cartao=self.cartao,
            data=data,
            valor=valor,
        )

    def _fatura(self, mes):
        resposta = self.cliente.get(f"{API}/cartoes/{self.cartao}/faturas/{mes}/")
        self.assertEqual(resposta.status_code, 200)
        return resposta.data

    def test_compra_depois_do_fechamento_cai_na_fatura_seguinte(self):
        self._no_cartao("2099-05-05", "100.00")
        self._no_cartao("2099-05-06", "40.50")
        maio = self._fatura("2099-05")
        junho = self._fatura("2099-06")
        self.assertEqual(Decimal(maio["total"]), Decimal("100.00"))
        self.assertEqual(Decimal(junho["total"]), Decimal("40.50"))
        self.assertEqual(maio["data_vencimento"], "2099-05-12")
        self.assertEqual(maio["situacao"], "aberta")
        self.assertEqual(maio["lancamentos"][0]["tipo"], "compra")

    def test_compra_no_cartao_entra_no_mes_da_fatura_e_paga_pela_fatura(self):
        id_despesa = self._no_cartao("2099-05-10", "80.00").data["id"]
        self.assertEqual(
            self.cliente.get(f"{API}/despesas/", {"mes": "2099-05"}).data["despesas"],
            [],
        )
        junho = self.cliente.get(f"{API}/despesas/", {"mes": "2099-06"}).data
        despesa = junho["despesas"][0]
        self.assertEqual(despesa["cartao"]["nome"], "Cartão Roxo")
        self.assertEqual(despesa["situacao"], "a_pagar")
        self.assertEqual(despesa["data_no_mes"], "2099-06-12")

        recusada = self.cliente.post(f"{API}/despesas/{id_despesa}/pagar/")
        self.assertEqual(recusada.status_code, 400)

        paga = self.cliente.post(f"{API}/cartoes/{self.cartao}/faturas/2099-06/pagar/")
        self.assertEqual(paga.status_code, 200)
        self.assertEqual(paga.data["situacao"], "paga")
        junho = self.cliente.get(f"{API}/despesas/", {"mes": "2099-06"}).data
        self.assertEqual(junho["despesas"][0]["situacao"], "paga")

        desfeita = self.cliente.post(
            f"{API}/cartoes/{self.cartao}/faturas/2099-06/desfazer-pagamento/"
        )
        self.assertNotEqual(desfeita.data["situacao"], "paga")

    def test_comprometido_e_limite_disponivel(self):
        self._no_cartao("2099-05-01", "1000.00")
        criar_despesa(
            self.cliente,
            self.categoria,
            forma_pagamento="parcelado",
            cartao=self.cartao,
            numero_parcelas=4,
            valor="400.00",
            data="2099-05-01",
        )
        cartao = self.cliente.get(f"{API}/cartoes/{self.cartao}/").data
        self.assertEqual(Decimal(cartao["comprometido"]), Decimal("1400.00"))
        self.assertEqual(Decimal(cartao["limite_disponivel"]), Decimal("3600.00"))

        self.cliente.post(f"{API}/cartoes/{self.cartao}/faturas/2099-05/pagar/")
        cartao = self.cliente.get(f"{API}/cartoes/{self.cartao}/").data
        self.assertEqual(Decimal(cartao["comprometido"]), Decimal("300.00"))

    def test_resumo_do_mes_agrupa_o_cartao_na_fatura(self):
        self._no_cartao("2099-05-01", "10.00")
        self._no_cartao("2099-05-02", "20.00")
        resumo = self.cliente.get(f"{API}/resumo-mes/", {"mes": "2099-05"}).data
        self.assertEqual(Decimal(resumo["total_despesas"]), Decimal("30.00"))
        proximas = resumo["proximas_a_pagar"]
        self.assertEqual(len(proximas), 1)
        self.assertEqual(proximas[0]["tipo"], "fatura")
        self.assertEqual(Decimal(proximas[0]["valor"]), Decimal("30.00"))

    def test_cartao_de_outro_usuario_nao_serve_para_despesa(self):
        outro = cliente_autenticado("bia@exemplo.com", "Bia")
        categoria_da_bia = criar_categoria(outro, "Da Bia")
        resposta = criar_despesa(
            outro,
            categoria_da_bia,
            forma_pagamento="cartao",
            cartao=self.cartao,
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("cartao", resposta.data["erros"])

    def test_mes_invalido_na_fatura(self):
        resposta = self.cliente.get(f"{API}/cartoes/{self.cartao}/faturas/2099-13/")
        self.assertEqual(resposta.status_code, 400)
