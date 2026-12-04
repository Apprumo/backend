from django.test import TestCase
from rest_framework.test import APIClient

from apps.autenticacao.models import PreferenciaAparencia

URL = "/api/v1/auth/usuario/aparencia/"


def _cliente(email):
    cliente = APIClient()
    cadastro = cliente.post(
        "/api/v1/auth/cadastro/",
        {"nome": "Ana", "email": email, "senha": "senha-segura-1"},
        format="json",
    )
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {cadastro.data['access']}")
    return cliente


class TestePreferenciaAparencia(TestCase):
    def setUp(self):
        self.cliente = _cliente("ana@exemplo.com")

    def test_sem_preferencia_devolve_o_padrao(self):
        resposta = self.cliente.get(URL)
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["modo"], "sistema")
        self.assertEqual(resposta.data["paleta"], "azul")
        self.assertIsNone(resposta.data["cor_primaria"])
        self.assertEqual(resposta.data["cores_graficos"], [])
        self.assertIn("mensagem", resposta.data)
        self.assertFalse(PreferenciaAparencia.objects.exists())

    def test_salva_e_devolve_em_outro_acesso(self):
        salva = self.cliente.patch(
            URL, {"modo": "escuro", "paleta": "ardosia"}, format="json"
        )
        self.assertEqual(salva.status_code, 200)
        outro_aparelho = APIClient()
        login = outro_aparelho.post(
            "/api/v1/auth/login/",
            {"email": "ana@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )
        outro_aparelho.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        lida = outro_aparelho.get(URL)
        self.assertEqual(lida.data["modo"], "escuro")
        self.assertEqual(lida.data["paleta"], "ardosia")

    def test_atualiza_sem_criar_outra(self):
        self.cliente.patch(URL, {"modo": "claro"}, format="json")
        self.cliente.patch(URL, {"paleta": "verde"}, format="json")
        self.assertEqual(PreferenciaAparencia.objects.count(), 1)
        preferencia = PreferenciaAparencia.objects.get()
        self.assertEqual(preferencia.modo, "claro")
        self.assertEqual(preferencia.paleta, "verde")
        self.assertIsNotNone(preferencia.atualizado_por)

    def test_recusa_paleta_inexistente(self):
        resposta = self.cliente.patch(URL, {"paleta": "rosa"}, format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("paleta", resposta.data["erros"])

    def test_personalizada_exige_cor_com_contraste(self):
        sem_cor = self.cliente.patch(URL, {"paleta": "personalizada"}, format="json")
        self.assertEqual(sem_cor.status_code, 400)
        clara = self.cliente.patch(
            URL,
            {"paleta": "personalizada", "cor_primaria": "#5B8EE6"},
            format="json",
        )
        self.assertEqual(clara.status_code, 400)
        self.assertIn("4,5:1", str(clara.data["erros"]["cor_primaria"]))
        boa = self.cliente.patch(
            URL,
            {"paleta": "personalizada", "cor_primaria": "#1a4596"},
            format="json",
        )
        self.assertEqual(boa.status_code, 200)
        self.assertEqual(boa.data["cor_primaria"], "#1A4596")

    def test_cores_dos_graficos_precisam_ser_sete(self):
        resposta = self.cliente.patch(
            URL,
            {
                "paleta": "personalizada",
                "cor_primaria": "#1A4596",
                "cores_graficos": ["#111111", "#222222"],
            },
            format="json",
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("cores_graficos", resposta.data["erros"])

    def test_paleta_pronta_limpa_as_cores_proprias(self):
        self.cliente.patch(
            URL,
            {"paleta": "personalizada", "cor_primaria": "#1A4596"},
            format="json",
        )
        resposta = self.cliente.patch(URL, {"paleta": "roxo"}, format="json")
        self.assertEqual(resposta.status_code, 200)
        self.assertIsNone(resposta.data["cor_primaria"])

    def test_usuario_nao_ve_aparencia_de_outro(self):
        self.cliente.patch(URL, {"modo": "escuro", "paleta": "roxo"}, format="json")
        outro = _cliente("bia@exemplo.com")
        resposta = outro.get(URL)
        self.assertEqual(resposta.data["modo"], "sistema")
        self.assertEqual(resposta.data["paleta"], "azul")

    def test_exige_autenticacao(self):
        self.assertEqual(APIClient().get(URL).status_code, 401)
