from apps.emprestimos.tests.apoio import URL, criar_emprestimo
from apps.financeiro.tests.apoio import cliente_autenticado
from django.test import TestCase


class TesteDevolucoes(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com", nome="Ana")

    def _emprestimo_parcelado(self, valor_total="400.00", quantidade=4):
        criado = criar_emprestimo(
            self.cliente, valor_total=valor_total, quantidade_parcelas=quantidade
        )
        return criado.data["id"]

    def test_devolucao_simples_sem_plano_de_parcelas(self):
        id_ = criar_emprestimo(self.cliente, valor_total="100.00").data["id"]
        resposta = self.cliente.post(
            f"{URL}{id_}/devolucoes/", {"valor": "40.00"}, format="json"
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["situacao"], "parcial")
        self.assertEqual(resposta.data["saldo_pendente"], "60.00")

    def test_devolucao_quita_emprestimo(self):
        id_ = criar_emprestimo(self.cliente, valor_total="100.00").data["id"]
        resposta = self.cliente.post(
            f"{URL}{id_}/devolucoes/", {"valor": "100.00"}, format="json"
        )
        self.assertEqual(resposta.data["situacao"], "quitado")

    def test_nao_aceita_devolucao_acima_do_saldo(self):
        id_ = criar_emprestimo(self.cliente, valor_total="100.00").data["id"]
        resposta = self.cliente.post(
            f"{URL}{id_}/devolucoes/", {"valor": "150.00"}, format="json"
        )
        self.assertEqual(resposta.status_code, 400)

    def test_nao_devolve_emprestimo_finalizado(self):
        id_ = criar_emprestimo(self.cliente, valor_total="100.00").data["id"]
        self.cliente.post(f"{URL}{id_}/finalizar/")
        resposta = self.cliente.post(
            f"{URL}{id_}/devolucoes/", {"valor": "10.00"}, format="json"
        )
        self.assertEqual(resposta.status_code, 400)

    def test_excedente_abate_da_ultima_parcela_nao_da_proxima(self):
        """Plano 4x R$100. Paga R$150 na parcela 1: ela quita (R$100) e o
        excedente de R$50 abate a parcela 4 (última), não a 2 (§EMP-10/11)."""
        id_ = self._emprestimo_parcelado(valor_total="400.00", quantidade=4)
        resposta = self.cliente.post(
            f"{URL}{id_}/devolucoes/", {"valor": "150.00"}, format="json"
        )
        parcelas = resposta.data["parcelas"]
        self.assertTrue(parcelas[0]["paga"])
        self.assertEqual(parcelas[0]["valor_pago"], "100.00")
        self.assertFalse(parcelas[1]["paga"])
        self.assertEqual(parcelas[1]["valor_pago"], "0.00")
        self.assertFalse(parcelas[2]["paga"])
        self.assertEqual(parcelas[2]["valor_pago"], "0.00")
        self.assertFalse(parcelas[3]["paga"])
        self.assertEqual(parcelas[3]["valor_pago"], "50.00")

    def test_excedente_em_cascata_quando_zera_a_ultima(self):
        """Mesmo plano; devolve R$350 de uma vez: parcela 1 quita (R$100),
        o excedente zera a parcela 4 (R$100) e depois a 3 (R$100); o resto
        (R$50) fica com a parcela 2, a próxima com saldo na cascata."""
        id_ = self._emprestimo_parcelado(valor_total="400.00", quantidade=4)
        resposta = self.cliente.post(
            f"{URL}{id_}/devolucoes/", {"valor": "350.00"}, format="json"
        )
        parcelas = resposta.data["parcelas"]
        self.assertTrue(parcelas[0]["paga"])
        self.assertEqual(parcelas[0]["valor_pago"], "100.00")
        self.assertFalse(parcelas[1]["paga"])
        self.assertEqual(parcelas[1]["valor_pago"], "50.00")
        self.assertTrue(parcelas[2]["paga"])
        self.assertEqual(parcelas[2]["valor_pago"], "100.00")
        self.assertTrue(parcelas[3]["paga"])
        self.assertEqual(parcelas[3]["valor_pago"], "100.00")

    def test_duas_devolucoes_seguidas_acumulam_na_parcela(self):
        id_ = self._emprestimo_parcelado(valor_total="200.00", quantidade=2)
        self.cliente.post(f"{URL}{id_}/devolucoes/", {"valor": "30.00"}, format="json")
        resposta = self.cliente.post(
            f"{URL}{id_}/devolucoes/", {"valor": "70.00"}, format="json"
        )
        parcelas = resposta.data["parcelas"]
        self.assertTrue(parcelas[0]["paga"])
        self.assertEqual(parcelas[0]["valor_pago"], "100.00")
        self.assertFalse(parcelas[1]["paga"])
        self.assertEqual(parcelas[1]["valor_pago"], "0.00")
