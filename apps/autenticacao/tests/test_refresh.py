from django.test import TestCase
from rest_framework.test import APIClient


class TesteRefresh(TestCase):
    def setUp(self):
        self.cliente = APIClient()
        cadastro = self.cliente.post(
            "/api/v1/auth/cadastro/",
            {"nome": "Ana", "email": "ana@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )
        self.refresh = cadastro.data["refresh"]

    def test_refresh_valido_e_blacklist(self):
        ok = self.cliente.post(
            "/api/v1/auth/refresh/",
            {"refresh": self.refresh},
            format="json",
        )
        self.assertEqual(ok.status_code, 200)
        self.assertIn("access", ok.data)
        self.assertIn("mensagem", ok.data)
        antigo = self.cliente.post(
            "/api/v1/auth/refresh/",
            {"refresh": self.refresh},
            format="json",
        )
        self.assertEqual(antigo.status_code, 401)
        self.assertIn("mensagem", antigo.data)
