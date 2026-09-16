from django.test import TestCase
from rest_framework.test import APIClient


class TesteSair(TestCase):
    def setUp(self):
        self.cliente = APIClient()
        cadastro = self.cliente.post(
            "/api/v1/auth/cadastro/",
            {"nome": "Ana", "email": "ana@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )
        self.refresh = cadastro.data["refresh"]

    def test_sair_200_com_mensagem(self):
        resposta = self.cliente.post(
            "/api/v1/auth/sair/",
            {"refresh": self.refresh},
            format="json",
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertIn("mensagem", resposta.data)
