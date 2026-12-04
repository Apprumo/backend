from django.test import TestCase

from apps.financeiro.models import Categoria
from apps.financeiro.tests.apoio import (
    API,
    cliente_autenticado,
    criar_categoria,
    criar_despesa,
)


class TesteCategorias(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")

    def test_cria_e_lista_categoria(self):
        criada = self.cliente.post(
            f"{API}/categorias/", {"nome": "  Mercado  "}, format="json"
        )
        self.assertEqual(criada.status_code, 201)
        self.assertEqual(criada.data["nome"], "Mercado")
        self.assertIn("mensagem", criada.data)

        lista = self.cliente.get(f"{API}/categorias/")
        self.assertEqual(lista.status_code, 200)
        self.assertEqual([c["nome"] for c in lista.data["categorias"]], ["Mercado"])

    def test_recusa_nome_repetido_sem_diferenciar_maiusculas(self):
        criar_categoria(self.cliente, "Mercado")
        repetida = self.cliente.post(
            f"{API}/categorias/", {"nome": "mercado"}, format="json"
        )
        self.assertEqual(repetida.status_code, 400)
        self.assertIn("nome", repetida.data["erros"])

    def test_ignora_usuario_no_body(self):
        outro = cliente_autenticado("bia@exemplo.com", "Bia")
        resposta = self.cliente.post(
            f"{API}/categorias/",
            {"nome": "Casa", "usuario": "qualquer", "usuario_id": "qualquer"},
            format="json",
        )
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(outro.get(f"{API}/categorias/").data["categorias"], [])

    def test_renomeia_categoria(self):
        id_categoria = criar_categoria(self.cliente, "Mercado")
        resposta = self.cliente.patch(
            f"{API}/categorias/{id_categoria}/", {"nome": "Feira"}, format="json"
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["nome"], "Feira")

    def test_exclui_logicamente_categoria_sem_despesas(self):
        id_categoria = criar_categoria(self.cliente)
        resposta = self.cliente.delete(f"{API}/categorias/{id_categoria}/")
        self.assertEqual(resposta.status_code, 200)
        self.assertIn("mensagem", resposta.data)
        self.assertTrue(Categoria.todos.get(pk=id_categoria).excluido)
        self.assertFalse(Categoria.objects.filter(pk=id_categoria).exists())

    def test_nao_exclui_categoria_com_despesas(self):
        id_categoria = criar_categoria(self.cliente)
        criar_despesa(self.cliente, id_categoria)
        resposta = self.cliente.delete(f"{API}/categorias/{id_categoria}/")
        self.assertEqual(resposta.status_code, 400)
        self.assertFalse(Categoria.todos.get(pk=id_categoria).excluido)

    def test_nome_de_categoria_excluida_pode_voltar(self):
        id_categoria = criar_categoria(self.cliente, "Mercado")
        self.cliente.delete(f"{API}/categorias/{id_categoria}/")
        resposta = self.cliente.post(
            f"{API}/categorias/", {"nome": "Mercado"}, format="json"
        )
        self.assertEqual(resposta.status_code, 201)

    def test_usuario_nao_acessa_categoria_de_outro(self):
        id_categoria = criar_categoria(self.cliente, "Mercado")
        outro = cliente_autenticado("bia@exemplo.com", "Bia")
        url = f"{API}/categorias/{id_categoria}/"
        self.assertEqual(outro.get(url).status_code, 404)
        self.assertEqual(
            outro.patch(url, {"nome": "Minha"}, format="json").status_code, 404
        )
        self.assertEqual(outro.delete(url).status_code, 404)
        self.assertEqual(outro.get(f"{API}/categorias/").data["categorias"], [])
        self.assertEqual(Categoria.objects.get(pk=id_categoria).nome, "Mercado")

    def test_exige_autenticacao(self):
        self.cliente.credentials()
        self.assertEqual(self.cliente.get(f"{API}/categorias/").status_code, 401)
