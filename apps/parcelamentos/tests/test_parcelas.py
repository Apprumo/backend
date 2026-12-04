from decimal import Decimal

from django.test import SimpleTestCase, TestCase

from apps.financeiro.tests.apoio import (
    API,
    cliente_autenticado,
    criar_cartao,
    criar_categoria,
    criar_despesa,
)
from apps.parcelamentos.models import Parcela
from apps.parcelamentos.services.parcelas import dividir


class TesteDivisao(SimpleTestCase):
    def test_trunca_e_a_diferenca_vai_na_ultima(self):
        self.assertEqual(
            dividir(Decimal("100.00"), 3),
            [Decimal("33.33"), Decimal("33.33"), Decimal("33.34")],
        )
        self.assertEqual(sum(dividir(Decimal("10.00"), 7)), Decimal("10.00"))


class TesteParcelas(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")
        self.categoria = criar_categoria(self.cliente)
        self.cartao = criar_cartao(self.cliente).data["id"]

    def _parcelado(self, **campos):
        corpo = {
            "forma_pagamento": "parcelado",
            "cartao": self.cartao,
            "numero_parcelas": 3,
            "valor": "100.00",
            "data": "2099-05-01",
            **campos,
        }
        return criar_despesa(self.cliente, self.categoria, **corpo)

    def _parcelas(self, id_despesa, cliente=None):
        return (cliente or self.cliente).get(f"{API}/despesas/{id_despesa}/parcelas/")

    def test_gera_as_parcelas_e_cada_uma_entra_num_mes(self):
        criada = self._parcelado()
        self.assertEqual(criada.status_code, 201)
        detalhe = self._parcelas(criada.data["id"]).data
        valores = [Decimal(p["valor"]) for p in detalhe["parcelas"]]
        self.assertEqual(
            valores, [Decimal("33.33"), Decimal("33.33"), Decimal("33.34")]
        )
        self.assertEqual(
            [p["mes_fatura"] for p in detalhe["parcelas"]],
            ["2099-05", "2099-06", "2099-07"],
        )
        self.assertEqual(
            [p["situacao"] for p in detalhe["parcelas"]],
            ["proxima", "futura", "futura"],
        )
        julho = self.cliente.get(f"{API}/despesas/", {"mes": "2099-07"}).data
        despesa = julho["despesas"][0]
        self.assertEqual(Decimal(despesa["valor"]), Decimal("33.34"))
        self.assertEqual(Decimal(despesa["valor_total"]), Decimal("100.00"))
        self.assertEqual(despesa["parcela"], {"numero": 3, "total": 3})
        self.assertEqual(
            self.cliente.get(f"{API}/despesas/", {"mes": "2099-08"}).data["despesas"],
            [],
        )

    def test_paga_em_ordem_e_desfaz_a_ultima(self):
        id_despesa = self._parcelado().data["id"]
        url = f"{API}/despesas/{id_despesa}/parcelas/"
        primeira = self.cliente.post(f"{url}pagar-proxima/")
        self.assertEqual(primeira.status_code, 200)
        segunda = self.cliente.post(f"{url}pagar-proxima/")
        self.assertEqual(
            [p["situacao"] for p in segunda.data["parcelas"]],
            ["paga", "paga", "proxima"],
        )
        self.assertEqual(segunda.data["pagas"], 2)
        self.assertEqual(Decimal(segunda.data["ja_pago"]), Decimal("66.66"))
        self.assertEqual(Decimal(segunda.data["falta_pagar"]), Decimal("33.34"))

        desfeita = self.cliente.post(f"{url}desfazer-ultima/")
        self.assertEqual(
            [p["situacao"] for p in desfeita.data["parcelas"]],
            ["paga", "proxima", "futura"],
        )
        maio = self.cliente.get(f"{API}/despesas/", {"mes": "2099-05"}).data
        self.assertEqual(maio["despesas"][0]["situacao"], "paga")

    def test_editar_numero_regera_so_as_nao_pagas(self):
        id_despesa = self._parcelado().data["id"]
        self.cliente.post(f"{API}/despesas/{id_despesa}/parcelas/pagar-proxima/")
        editada = self.cliente.patch(
            f"{API}/despesas/{id_despesa}/", {"numero_parcelas": 2}, format="json"
        )
        self.assertEqual(editada.status_code, 200)
        parcelas = self._parcelas(id_despesa).data["parcelas"]
        self.assertEqual(
            [Decimal(p["valor"]) for p in parcelas],
            [Decimal("33.33"), Decimal("66.67")],
        )
        self.assertEqual(Parcela.objects.filter(despesa_id=id_despesa).count(), 2)

    def test_com_parcela_paga_nao_muda_data_nem_forma(self):
        id_despesa = self._parcelado().data["id"]
        self.cliente.post(f"{API}/despesas/{id_despesa}/parcelas/pagar-proxima/")
        resposta = self.cliente.patch(
            f"{API}/despesas/{id_despesa}/", {"data": "2099-06-01"}, format="json"
        )
        self.assertEqual(resposta.status_code, 400)

    def test_deixar_de_ser_parcelado_remove_as_parcelas(self):
        id_despesa = self._parcelado().data["id"]
        resposta = self.cliente.patch(
            f"{API}/despesas/{id_despesa}/",
            {"forma_pagamento": "cartao"},
            format="json",
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertIsNone(resposta.data["numero_parcelas"])
        self.assertFalse(Parcela.objects.filter(despesa_id=id_despesa).exists())

    def test_recusa_numero_fora_de_2_a_48_e_parcelado_fixo(self):
        self.assertEqual(self._parcelado(numero_parcelas=1).status_code, 400)
        self.assertEqual(self._parcelado(numero_parcelas=49).status_code, 400)
        fixo = self._parcelado(repeticao="fixa")
        self.assertEqual(fixo.status_code, 400)
        self.assertIn("repeticao", fixo.data["erros"])

    def test_simula_sem_salvar(self):
        resposta = self.cliente.post(
            f"{API}/parcelamentos/simular/",
            {"valor": "100.00", "numero_parcelas": 3},
            format="json",
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(Decimal(resposta.data["valor_parcela"]), Decimal("33.33"))
        self.assertEqual(Decimal(resposta.data["valor_ultima"]), Decimal("33.34"))
        self.assertFalse(Parcela.objects.exists())

    def test_comprometido_do_mes_inclui_parcelas_futuras(self):
        self._parcelado()
        resumo = self.cliente.get(f"{API}/resumo-mes/", {"mes": "2099-05"}).data
        self.assertEqual(Decimal(resumo["total_despesas"]), Decimal("33.33"))
        self.assertEqual(Decimal(resumo["comprometido"]), Decimal("100.00"))

    def test_usuario_nao_acessa_parcelas_de_outro(self):
        id_despesa = self._parcelado().data["id"]
        outro = cliente_autenticado("bia@exemplo.com", "Bia")
        self.assertEqual(self._parcelas(id_despesa, outro).status_code, 404)
        pagar = outro.post(f"{API}/despesas/{id_despesa}/parcelas/pagar-proxima/")
        self.assertEqual(pagar.status_code, 404)
        self.assertFalse(Parcela.objects.filter(paga=True).exists())
