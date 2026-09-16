from django.test import TestCase
from rest_framework.test import APIClient


class TesteLogin(TestCase):
    def setUp(self):
        self.cliente = APIClient()
        self.cliente.post(
            "/api/v1/auth/cadastro/",
            {"nome": "Ana", "email": "ana@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )

    def test_login_200_e_senha_errada_401(self):
        ok = self.cliente.post(
            "/api/v1/auth/login/",
            {"email": "ana@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )
        self.assertEqual(ok.status_code, 200)
        self.assertIn("access", ok.data)
        self.assertIn("mensagem", ok.data)
        falha = self.cliente.post(
            "/api/v1/auth/login/",
            {"email": "ana@exemplo.com", "senha": "errada-errada"},
            format="json",
        )
        self.assertEqual(falha.status_code, 401)
        self.assertEqual(falha.data["mensagem"], "E-mail ou senha inválidos.")

    def test_usuario_excluido_nao_autentica(self):
        cadastro = self.cliente.post(
            "/api/v1/auth/cadastro/",
            {"nome": "Bia", "email": "bia@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )
        self.cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {cadastro.data['access']}")
        self.cliente.post("/api/v1/auth/usuario/excluir/")
        self.cliente.credentials()
        login = self.cliente.post(
            "/api/v1/auth/login/",
            {"email": "bia@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )
        self.assertEqual(login.status_code, 401)
        self.assertIn("mensagem", login.data)
