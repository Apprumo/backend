from django.test import TestCase
from rest_framework.test import APIClient

from apps.autenticacao.models import Usuario


class TesteCadastro(TestCase):
    def setUp(self):
        self.cliente = APIClient()

    def test_cadastro_201_sem_senha_no_json(self):
        resposta = self.cliente.post(
            "/api/v1/auth/cadastro/",
            {
                "nome": "Ana Silva",
                "email": "ana@exemplo.com",
                "senha": "senha-segura-1",
                "usuario_id": "nao-deve-valer",
            },
            format="json",
        )
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.data["email"], "ana@exemplo.com")
        self.assertEqual(resposta.data["nome"], "Ana Silva")
        self.assertIn("mensagem", resposta.data)
        self.assertNotIn("senha", resposta.data)
        self.assertNotIn("password", resposta.data)
        self.assertIn("access", resposta.data)
        self.assertIn("refresh", resposta.data)

    def test_cadastro_so_preenche_trilha_de_criacao(self):
        self.cliente.post(
            "/api/v1/auth/cadastro/",
            {
                "nome": "Ana",
                "email": "ana@exemplo.com",
                "senha": "senha-segura-1",
            },
            format="json",
        )
        usuario = Usuario.objects.get(email="ana@exemplo.com")
        self.assertEqual(usuario.criado_por_id, usuario.id)
        self.assertIsNotNone(usuario.criado_em)
        self.assertIsNone(usuario.atualizado_por_id)
        self.assertIsNone(usuario.atualizado_em)

    def test_cadastro_email_duplicado_400(self):
        payload = {
            "nome": "Ana",
            "email": "ana@exemplo.com",
            "senha": "senha-segura-1",
        }
        self.assertEqual(
            self.cliente.post(
                "/api/v1/auth/cadastro/", payload, format="json"
            ).status_code,
            201,
        )
        resposta = self.cliente.post("/api/v1/auth/cadastro/", payload, format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("mensagem", resposta.data)
        self.assertIn("erros", resposta.data)
