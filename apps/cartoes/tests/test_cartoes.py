from decimal import Decimal

from django.test import TestCase

from apps.cartoes.models import Cartao
from apps.financeiro.tests.apoio import API, cliente_autenticado, criar_cartao


class TesteCartoes(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")

    def test_cadastra_e_lista_com_limite_disponivel(self):
        criado = criar_cartao(self.cliente)
        self.assertEqual(criado.status_code, 201)
        self.assertIn("mensagem", criado.data)
        self.assertEqual(criado.data["final"], "1234")
        lista = self.cliente.get(f"{API}/cartoes/")
        self.assertEqual(lista.status_code, 200)
        cartao = lista.data["cartoes"][0]
        self.assertEqual(cartao["nome"], "Cartão Roxo")
        self.assertEqual(Decimal(cartao["comprometido"]), Decimal("0.00"))
        self.assertEqual(Decimal(cartao["limite_disponivel"]), Decimal("5000.00"))
        self.assertIn("situacao", cartao["fatura_atual"])

    def test_final_so_com_quatro_digitos_e_nunca_guarda_o_numero(self):
        errado = criar_cartao(self.cliente, final="12345")
        self.assertEqual(errado.status_code, 400)
        self.assertIn("final", errado.data["erros"])
        sem_final = criar_cartao(
            self.cliente,
            final="",
            numero="4111111111111111",
            validade="12/30",
            cvv="123",
        )
        self.assertEqual(sem_final.status_code, 201)
        self.assertIsNone(sem_final.data["final"])
        self.assertNotIn("numero", sem_final.data)
        self.assertNotIn("cvv", sem_final.data)

    def test_recusa_dia_fora_do_mes_e_limite_negativo(self):
        resposta = criar_cartao(self.cliente, dia_fechamento=0, limite="-1.00")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("dia_fechamento", resposta.data["erros"])
        self.assertIn("limite", resposta.data["erros"])

    def test_edita_e_exclui_logicamente(self):
        id_cartao = criar_cartao(self.cliente).data["id"]
        editado = self.cliente.patch(
            f"{API}/cartoes/{id_cartao}/", {"nome": "Roxinho"}, format="json"
        )
        self.assertEqual(editado.status_code, 200)
        self.assertEqual(editado.data["nome"], "Roxinho")
        excluido = self.cliente.delete(f"{API}/cartoes/{id_cartao}/")
        self.assertEqual(excluido.status_code, 200)
        self.assertTrue(Cartao.todos.get(pk=id_cartao).excluido)
        self.assertEqual(self.cliente.get(f"{API}/cartoes/").data["cartoes"], [])

    def test_usuario_nao_acessa_cartao_de_outro(self):
        id_cartao = criar_cartao(self.cliente).data["id"]
        outro = cliente_autenticado("bia@exemplo.com", "Bia")
        url = f"{API}/cartoes/{id_cartao}/"
        self.assertEqual(outro.get(url).status_code, 404)
        self.assertEqual(
            outro.patch(url, {"nome": "Meu"}, format="json").status_code, 404
        )
        self.assertEqual(outro.delete(url).status_code, 404)
        self.assertEqual(outro.get(f"{url}faturas/2099-05/").status_code, 404)
        self.assertEqual(outro.post(f"{url}faturas/2099-05/pagar/").status_code, 404)
        self.assertEqual(outro.get(f"{API}/cartoes/").data["cartoes"], [])
        self.assertFalse(Cartao.todos.get(pk=id_cartao).excluido)
