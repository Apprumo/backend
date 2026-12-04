from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from apps.autenticacao.helpers.limite import LimiteLoginPorEmail, LimiteLoginPorIp


class TesteLimiteLogin(TestCase):
    def setUp(self):
        cache.clear()
        self.cliente = APIClient()
        self.cliente.post(
            "/api/v1/auth/cadastro/",
            {"nome": "Ana", "email": "ana@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )

    def tearDown(self):
        cache.clear()

    def tentar(self, email="ana@exemplo.com", senha="errada-123", ip="10.0.0.1", **extra):
        return self.cliente.post(
            "/api/v1/auth/login/",
            {"email": email, "senha": senha},
            format="json",
            REMOTE_ADDR=ip,
            **extra,
        )

    def test_bloqueia_por_email_mesmo_trocando_de_ip(self):
        with mock.patch.object(LimiteLoginPorEmail, "rate", "3/hour", create=True):
            for ip in ["10.0.0.1", "10.0.0.2", "10.0.0.3"]:
                self.assertEqual(self.tentar(ip=ip).status_code, 401)
            bloqueado = self.tentar(ip="10.0.0.4", senha="senha-segura-1")
        self.assertEqual(bloqueado.status_code, 429)
        self.assertIn("mensagem", bloqueado.data)

    def test_e_mail_e_comparado_sem_maiusculas_nem_espacos(self):
        with mock.patch.object(LimiteLoginPorEmail, "rate", "2/hour", create=True):
            self.tentar(email="ana@exemplo.com")
            self.tentar(email=" ANA@Exemplo.com ")
            self.assertEqual(self.tentar(email="Ana@exemplo.com").status_code, 429)

    def test_bloqueia_por_ip_em_varias_contas(self):
        with mock.patch.object(LimiteLoginPorIp, "rate", "3/hour", create=True):
            for numero in range(3):
                self.tentar(email=f"alvo{numero}@exemplo.com")
            self.assertEqual(self.tentar(email="outro@exemplo.com").status_code, 429)

    def test_x_forwarded_for_forjado_nao_escapa_do_limite_por_ip(self):
        with mock.patch.object(LimiteLoginPorIp, "rate", "2/hour", create=True):
            self.tentar(email="a@exemplo.com", HTTP_X_FORWARDED_FOR="1.1.1.1")
            self.tentar(email="b@exemplo.com", HTTP_X_FORWARDED_FOR="2.2.2.2")
            resposta = self.tentar(email="c@exemplo.com", HTTP_X_FORWARDED_FOR="3.3.3.3")
        self.assertEqual(resposta.status_code, 429)

    def test_login_correto_dentro_do_limite_funciona(self):
        self.assertEqual(self.tentar(senha="senha-segura-1").status_code, 200)


class TesteSairEncerraAccess(TestCase):
    def setUp(self):
        cache.clear()
        self.cliente = APIClient()
        self.cliente.post(
            "/api/v1/auth/cadastro/",
            {"nome": "Ana", "email": "ana@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )

    def entrar(self):
        return self.cliente.post(
            "/api/v1/auth/login/",
            {"email": "ana@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        ).data

    def consultar(self, access):
        cliente = APIClient()
        cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        return cliente.get("/api/v1/auth/usuario/").status_code

    def test_sair_recusa_o_access_deste_dispositivo_na_hora(self):
        celular = self.entrar()
        self.assertEqual(self.consultar(celular["access"]), 200)
        self.cliente.post("/api/v1/auth/sair/", {"refresh": celular["refresh"]}, format="json")
        self.assertEqual(self.consultar(celular["access"]), 401)

    def test_sair_nao_derruba_outros_dispositivos(self):
        celular = self.entrar()
        computador = self.entrar()
        self.cliente.post("/api/v1/auth/sair/", {"refresh": celular["refresh"]}, format="json")
        self.assertEqual(self.consultar(computador["access"]), 200)

    def test_refresh_mantem_a_sessao_do_dispositivo(self):
        celular = self.entrar()
        renovado = self.cliente.post(
            "/api/v1/auth/refresh/", {"refresh": celular["refresh"]}, format="json"
        ).data
        self.cliente.post("/api/v1/auth/sair/", {"refresh": renovado["refresh"]}, format="json")
        self.assertEqual(self.consultar(renovado["access"]), 401)
