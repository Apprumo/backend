from decimal import Decimal

from django.test import TestCase

from apps.financeiro.tests.apoio import (
    API,
    cliente_autenticado,
    criar_categoria,
    criar_despesa,
    criar_renda,
)


class TesteResumoMes(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")
        mercado = criar_categoria(self.cliente, "Mercado")
        casa = criar_categoria(self.cliente, "Casa")
        criar_renda(
            self.cliente, valor="5000.00", tipo="fixa", mes_referencia="2099-01"
        )
        criar_renda(self.cliente, valor="300.00", tipo="extra")
        criar_despesa(self.cliente, mercado, valor="100.10")
        paga = criar_despesa(
            self.cliente, casa, valor="200.00", forma_pagamento="conta_a_pagar"
        ).data["id"]
        self.cliente.post(f"{API}/despesas/{paga}/pagar/", format="json")
        criar_despesa(
            self.cliente,
            casa,
            valor="50.25",
            forma_pagamento="conta_a_pagar",
            descricao="Luz",
            data="2099-05-20",
        )

    def _resumo(self, mes, cliente=None):
        resposta = (cliente or self.cliente).get(f"{API}/resumo-mes/", {"mes": mes})
        self.assertEqual(resposta.status_code, 200)
        self.assertIn("mensagem", resposta.data)
        return resposta.data

    def test_calcula_totais_e_saldos_do_mes(self):
        resumo = self._resumo("2099-05")
        esperado = {
            "total_rendas": "5300.00",
            "total_despesas": "350.35",
            "despesas_pagas": "300.10",
            "despesas_a_pagar": "50.25",
            "despesas_atrasadas": "0.00",
            "guardado_no_mes": "0.00",
            "investido_no_mes": "0.00",
            "saldo_atual": "4999.90",
            "saldo_previsto": "4949.65",
            "comprometido": "50.25",
        }
        for campo, valor in esperado.items():
            self.assertEqual(Decimal(resumo[campo]), Decimal(valor), campo)
        self.assertEqual(resumo["mes"], "2099-05")

    def test_gastos_por_categoria_fecham_cem_por_cento(self):
        gastos = self._resumo("2099-05")["gastos_por_categoria"]
        self.assertEqual([g["categoria"]["nome"] for g in gastos], ["Casa", "Mercado"])
        self.assertEqual(Decimal(gastos[0]["total"]), Decimal("250.25"))
        soma = sum(Decimal(g["percentual"]) for g in gastos)
        self.assertEqual(soma, Decimal("100.0"))

    def test_proximas_a_pagar_trazem_so_as_nao_pagas(self):
        proximas = self._resumo("2099-05")["proximas_a_pagar"]
        self.assertEqual([p["descricao"] for p in proximas], ["Luz"])

    def test_mes_seguinte_so_tem_a_renda_fixa(self):
        resumo = self._resumo("2099-06")
        self.assertEqual(Decimal(resumo["total_rendas"]), Decimal("5000.00"))
        self.assertEqual(Decimal(resumo["total_despesas"]), Decimal("0.00"))
        self.assertEqual(resumo["gastos_por_categoria"], [])

    def test_mes_invalido(self):
        resposta = self.cliente.get(f"{API}/resumo-mes/", {"mes": "maio"})
        self.assertEqual(resposta.status_code, 400)

    def test_usuario_nao_ve_resumo_de_outro(self):
        outro = cliente_autenticado("bia@exemplo.com", "Bia")
        resumo = self._resumo("2099-05", outro)
        self.assertEqual(Decimal(resumo["total_rendas"]), Decimal("0.00"))
        self.assertEqual(Decimal(resumo["total_despesas"]), Decimal("0.00"))
        self.assertEqual(resumo["proximas_a_pagar"], [])
