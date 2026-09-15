from django.test import TestCase
from rest_framework.test import APIClient

from apps.autenticacao.models import Usuario
from apps.autenticacao.services.recuperacao import montar_token


class TesteRecuperacao(TestCase):
    def setUp(self):
        self.cliente = APIClient()
        self.cliente.post(
            "/api/v1/auth/cadastro/",
            {"nome": "Ana", "email": "ana@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )

    def test_recuperacao_204_existente_e_inexistente(self):
        existe = self.cliente.post(
            "/api/v1/auth/recuperacao/",
            {"email": "ana@exemplo.com"},
            format="json",
        )
        nao = self.cliente.post(
            "/api/v1/auth/recuperacao/",
            {"email": "ninguem@exemplo.com"},
            format="json",
        )
        self.assertEqual(existe.status_code, 204)
        self.assertEqual(nao.status_code, 204)

    def test_confirmar_token_valido_e_invalido(self):
        usuario = Usuario.objects.get(email="ana@exemplo.com")
        token = montar_token(usuario)
        ok = self.cliente.post(
            "/api/v1/auth/recuperacao/confirmar/",
            {"token": token, "nova_senha": "outra-senha-9"},
            format="json",
        )
        self.assertEqual(ok.status_code, 204)
        login = self.cliente.post(
            "/api/v1/auth/login/",
            {"email": "ana@exemplo.com", "senha": "outra-senha-9"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        falha = self.cliente.post(
            "/api/v1/auth/recuperacao/confirmar/",
            {"token": "token.falso", "nova_senha": "outra-senha-9"},
            format="json",
        )
        self.assertEqual(falha.status_code, 400)
