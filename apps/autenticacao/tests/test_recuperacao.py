from django.conf import settings
from django.core import mail
from django.test import TestCase
from rest_framework.test import APIClient

from apps.autenticacao.models import Usuario
from apps.autenticacao.services.recuperacao import montar_token, normalizar_token


class TesteRecuperacao(TestCase):
    def setUp(self):
        self.cliente = APIClient()
        self.cliente.post(
            "/api/v1/auth/cadastro/",
            {"nome": "Ana", "email": "ana@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )

    def test_recuperacao_envia_link_quando_email_existe(self):
        resposta = self.cliente.post(
            "/api/v1/auth/recuperacao/",
            {"email": "ana@exemplo.com"},
            format="json",
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertIn("mensagem", resposta.data)
        self.assertEqual(len(mail.outbox), 1)
        mensagem = mail.outbox[0]
        link = f"{settings.FRONTEND_URL}/recuperar/nova#token="
        self.assertIn(link, mensagem.body)
        html = mensagem.alternatives[0][0]
        self.assertIn(f'href="{link}', html)

    def test_recuperacao_email_inexistente_404(self):
        resposta = self.cliente.post(
            "/api/v1/auth/recuperacao/",
            {"email": "ninguem@exemplo.com"},
            format="json",
        )
        self.assertEqual(resposta.status_code, 404)
        self.assertEqual(
            resposta.data["mensagem"],
            "Não encontramos uma conta vinculada a este e-mail.",
        )
        self.assertEqual(len(mail.outbox), 0)

    def test_confirmar_token_valido_e_invalido(self):
        usuario = Usuario.objects.get(email="ana@exemplo.com")
        token = montar_token(usuario)
        ok = self.cliente.post(
            "/api/v1/auth/recuperacao/confirmar/",
            {"token": token, "nova_senha": "outra-senha-9"},
            format="json",
        )
        self.assertEqual(ok.status_code, 200)
        self.assertIn("mensagem", ok.data)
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
        self.assertEqual(falha.data["mensagem"], "Token inválido ou expirado.")

    def test_novo_pedido_invalida_token_anterior(self):
        usuario = Usuario.objects.get(email="ana@exemplo.com")
        antigo = montar_token(usuario)
        self.cliente.post(
            "/api/v1/auth/recuperacao/",
            {"email": "ana@exemplo.com"},
            format="json",
        )
        falha = self.cliente.post(
            "/api/v1/auth/recuperacao/confirmar/",
            {"token": antigo, "nova_senha": "outra-senha-9"},
            format="json",
        )
        self.assertEqual(falha.status_code, 400)

    def test_confirmar_rejeita_senha_fraca(self):
        usuario = Usuario.objects.get(email="ana@exemplo.com")
        token = montar_token(usuario)
        resposta = self.cliente.post(
            "/api/v1/auth/recuperacao/confirmar/",
            {"token": token, "nova_senha": "12345678"},
            format="json",
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("mensagem", resposta.data)

    def test_normalizar_token_remove_artefato_quoted_printable(self):
        token = (
            "MTEzOTZmNjUtZDc1ZC00NGQ3LTgyMWEtZTgxZGRkZjc4NDhi"
            ".dezqc0-99f0b7259ff3b797343c7845635739b0"
        )
        mangled = (
            "3DMTEzOTZmNjUtZDc1ZC00NGQ3LTgyMWEt="
            "ZTgxZGRkZjc4NDhi.dezqc0-99f0b7259ff3b797343c7845635739b0"
        )
        self.assertEqual(normalizar_token(mangled), token)

    def test_confirmar_aceita_token_corrompido_pelo_email(self):
        usuario = Usuario.objects.get(email="ana@exemplo.com")
        token = montar_token(usuario)
        uid, resto = token.split(".", 1)
        meio = max(len(uid) // 2, 1)
        mangled = f"3D{uid[:meio]}={uid[meio:]}.{resto}"
        ok = self.cliente.post(
            "/api/v1/auth/recuperacao/confirmar/",
            {"token": mangled, "nova_senha": "outra-senha-9"},
            format="json",
        )
        self.assertEqual(ok.status_code, 200)
