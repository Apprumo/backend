from django.core import mail
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.autenticacao.models import Usuario
from apps.autenticacao.services.recuperacao import montar_token


class TesteEncerramentoSessoes(TestCase):
    def setUp(self):
        self.cliente = APIClient()
        cadastro = self.cliente.post(
            "/api/v1/auth/cadastro/",
            {"nome": "Ana", "email": "ana@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )
        self.access = cadastro.data["access"]
        self.refresh = cadastro.data["refresh"]
        self.usuario = Usuario.objects.get(email="ana@exemplo.com")

    def redefinir_senha(self):
        # Busca o usuário atualizado: o token de recuperação usa o `last_login`
        # na assinatura, e algum teste loga num outro dispositivo antes de
        # chamar isto, o que muda o `last_login` no banco (`self.usuario`, em
        # memória desde o `setUp`, ficaria desatualizado e geraria um token
        # que o backend recusaria como inválido).
        usuario_atual = Usuario.objects.get(pk=self.usuario.pk)
        resposta = APIClient().post(
            "/api/v1/auth/recuperacao/confirmar/",
            {"token": montar_token(usuario_atual), "nova_senha": "outra-senha-9"},
            format="json",
        )
        self.assertEqual(resposta.status_code, 200)

    def consultar_usuario(self, access):
        cliente = APIClient()
        cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        return cliente.get("/api/v1/auth/usuario/")

    def test_redefinir_senha_derruba_access_na_hora(self):
        self.assertEqual(self.consultar_usuario(self.access).status_code, 200)
        self.redefinir_senha()
        resposta = self.consultar_usuario(self.access)
        self.assertEqual(resposta.status_code, 401)
        self.assertEqual(resposta.data["mensagem"], "Sessão encerrada. Entre novamente.")

    def test_redefinir_senha_derruba_refresh(self):
        self.redefinir_senha()
        resposta = self.cliente.post(
            "/api/v1/auth/refresh/",
            {"refresh": self.refresh},
            format="json",
        )
        self.assertEqual(resposta.status_code, 401)
        self.assertIn("mensagem", resposta.data)

    def test_redefinir_senha_avisa_o_dono_por_email(self):
        self.redefinir_senha()
        assuntos = [mensagem.subject for mensagem in mail.outbox]
        self.assertIn("Apprumo — sua senha foi alterada", assuntos)
        aviso = next(m for m in mail.outbox if m.subject == "Apprumo — sua senha foi alterada")
        self.assertEqual(aviso.to, ["ana@exemplo.com"])
        self.assertNotIn("outra-senha-9", aviso.body)

    def test_login_depois_de_redefinir_gera_sessao_valida(self):
        self.redefinir_senha()
        login = self.cliente.post(
            "/api/v1/auth/login/",
            {"email": "ana@exemplo.com", "senha": "outra-senha-9"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        self.assertEqual(self.consultar_usuario(login.data["access"]).status_code, 200)
        renovado = self.cliente.post(
            "/api/v1/auth/refresh/",
            {"refresh": login.data["refresh"]},
            format="json",
        )
        self.assertEqual(renovado.status_code, 200)
        self.assertEqual(self.consultar_usuario(renovado.data["access"]).status_code, 200)

    def test_redefinir_senha_derruba_todos_os_dispositivos(self):
        outro_dispositivo = self.cliente.post(
            "/api/v1/auth/login/",
            {"email": "ana@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        ).data
        self.redefinir_senha()
        self.assertEqual(self.consultar_usuario(self.access).status_code, 401)
        self.assertEqual(self.consultar_usuario(outro_dispositivo["access"]).status_code, 401)

    def test_excluir_conta_derruba_access_na_hora(self):
        cliente = APIClient()
        cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        self.assertEqual(cliente.post("/api/v1/auth/usuario/excluir/").status_code, 200)
        self.assertEqual(self.consultar_usuario(self.access).status_code, 401)

    def test_token_sem_versao_de_sessao_e_recusado(self):
        refresh_sem_versao = RefreshToken.for_user(self.usuario)
        resposta = self.consultar_usuario(str(refresh_sem_versao.access_token))
        self.assertEqual(resposta.status_code, 401)
