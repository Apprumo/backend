from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken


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

    def test_sessao_expira_apos_30_minutos_sem_uso(self):
        refresh = RefreshToken(self.refresh)
        self.assertEqual(refresh["exp"] - refresh["iat"], 30 * 60)

    def test_access_dura_5_minutos(self):
        refresh = RefreshToken(self.refresh)
        acesso = AccessToken(str(refresh.access_token))
        self.assertEqual(acesso["exp"] - acesso["iat"], 5 * 60)

    def test_refresh_renova_a_janela_de_30_minutos(self):
        # `iat` do refresh antigo precisa ser lido ANTES de usá-lo: o endpoint
        # de refresh o coloca na blacklist (rotação), e reconstruir
        # `RefreshToken(self.refresh)` depois disso levanta `TokenError`
        # (`verify()` checa a blacklist), em vez de só ler o payload.
        iat_antigo = RefreshToken(self.refresh)["iat"]
        resposta = self.cliente.post(
            "/api/v1/auth/refresh/",
            {"refresh": self.refresh},
            format="json",
        )
        self.assertEqual(resposta.status_code, 200)
        novo = RefreshToken(resposta.data["refresh"])
        self.assertEqual(novo["exp"] - novo["iat"], 30 * 60)
        self.assertGreaterEqual(novo["iat"], iat_antigo)
