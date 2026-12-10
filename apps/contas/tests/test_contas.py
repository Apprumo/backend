from django.test import TestCase

from apps.financeiro.tests.apoio import API, cliente_autenticado

URL = f"{API}/contas-bancarias/"


class TesteContas(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")

    def _criar(self, **campos):
        corpo = {
            "banco": "nubank",
            "tipo": "digital",
            "apelido": "Nubank Ana",
            **campos,
        }
        return self.cliente.post(URL, corpo, format="json")

    def test_cria_lista_e_avisa_mes_sem_importar(self):
        criada = self._criar()
        self.assertEqual(criada.status_code, 201)
        self.assertTrue(criada.data["formatos"]["ofx"])
        self.assertFalse(criada.data["formatos"]["pdf_conta"])
        conta = self.cliente.get(URL).data["contas"][0]
        self.assertEqual(conta["nome_banco"], "Nubank")
        self.assertTrue(conta["falta_importar_mes"])
        self.assertIsNone(conta["ultima_importacao"])

    def test_banco_invalido_e_isolamento(self):
        self.assertEqual(self._criar(banco="xyz").status_code, 400)
        id_ = self._criar().data["id"]
        outro = cliente_autenticado("bia@exemplo.com")
        self.assertEqual(outro.get(f"{URL}{id_}/").status_code, 404)
        self.assertEqual(outro.delete(f"{URL}{id_}/").status_code, 404)

    def test_excluir_e_logico(self):
        id_ = self._criar().data["id"]
        self.assertEqual(self.cliente.delete(f"{URL}{id_}/").status_code, 200)
        self.assertEqual(self.cliente.get(URL).data["contas"], [])
