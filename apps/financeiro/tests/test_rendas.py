from decimal import Decimal

from django.test import TestCase

from apps.financeiro.models import Renda
from apps.financeiro.tests.apoio import API, cliente_autenticado, criar_renda


class TesteRendas(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")

    def _rendas_do_mes(self, mes, cliente=None):
        resposta = (cliente or self.cliente).get(f"{API}/rendas/", {"mes": mes})
        self.assertEqual(resposta.status_code, 200)
        return resposta.data["rendas"]

    def test_renda_extra_vale_so_no_mes(self):
        criada = criar_renda(self.cliente, tipo="extra", valor="300.50")
        self.assertEqual(criada.status_code, 201)
        self.assertEqual(criada.data["mes_referencia"], "2099-05")
        rendas = self._rendas_do_mes("2099-05")
        self.assertEqual(Decimal(rendas[0]["valor"]), Decimal("300.50"))
        self.assertEqual(self._rendas_do_mes("2099-06"), [])

    def test_renda_fixa_vale_nos_meses_seguintes_ate_encerrar(self):
        id_renda = criar_renda(self.cliente).data["id"]
        self.assertEqual(self._rendas_do_mes("2099-04"), [])
        self.assertEqual(len(self._rendas_do_mes("2100-01")), 1)

        encerrada = self.cliente.post(
            f"{API}/rendas/{id_renda}/encerrar/", {"mes": "2099-07"}, format="json"
        )
        self.assertEqual(encerrada.status_code, 200)
        self.assertEqual(len(self._rendas_do_mes("2099-07")), 1)
        self.assertEqual(self._rendas_do_mes("2099-08"), [])

    def test_nao_encerra_renda_extra(self):
        id_renda = criar_renda(self.cliente, tipo="extra").data["id"]
        resposta = self.cliente.post(f"{API}/rendas/{id_renda}/encerrar/")
        self.assertEqual(resposta.status_code, 400)

    def test_recusa_mes_fora_do_periodo_valido(self):
        resposta = criar_renda(self.cliente, mes_referencia="1999-12")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("mes_referencia", resposta.data["erros"])

    def test_edita_e_exclui_logicamente(self):
        id_renda = criar_renda(self.cliente).data["id"]
        editada = self.cliente.patch(
            f"{API}/rendas/{id_renda}/", {"valor": "1200.00"}, format="json"
        )
        self.assertEqual(editada.status_code, 200)
        self.assertEqual(Decimal(editada.data["valor"]), Decimal("1200.00"))
        excluida = self.cliente.delete(f"{API}/rendas/{id_renda}/")
        self.assertEqual(excluida.status_code, 200)
        self.assertTrue(Renda.todos.get(pk=id_renda).excluido)

    def test_usuario_nao_acessa_renda_de_outro(self):
        id_renda = criar_renda(self.cliente).data["id"]
        outro = cliente_autenticado("bia@exemplo.com", "Bia")
        url = f"{API}/rendas/{id_renda}/"
        self.assertEqual(outro.get(url).status_code, 404)
        self.assertEqual(
            outro.patch(url, {"valor": "1.00"}, format="json").status_code, 404
        )
        self.assertEqual(outro.delete(url).status_code, 404)
        self.assertEqual(self._rendas_do_mes("2099-05", outro), [])
