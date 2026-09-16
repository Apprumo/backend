from django.test import TestCase
from rest_framework.test import APIClient

from apps.autenticacao.models import Usuario


class TesteUsuarioApi(TestCase):
    def setUp(self):
        self.cliente = APIClient()
        cadastro = self.cliente.post(
            "/api/v1/auth/cadastro/",
            {"nome": "Ana", "email": "ana@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )
        self.access = cadastro.data["access"]
        self.id_ana = cadastro.data["id"]

    def test_get_usuario_401_sem_token_e_200_com_token(self):
        sem = self.cliente.get("/api/v1/auth/usuario/")
        self.assertEqual(sem.status_code, 401)
        self.assertIn("mensagem", sem.data)
        self.cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        com = self.cliente.get("/api/v1/auth/usuario/", {"usuario_id": "outro"})
        self.assertEqual(com.status_code, 200)
        self.assertEqual(str(com.data["id"]), str(self.id_ana))
        self.assertEqual(com.data["email"], "ana@exemplo.com")
        self.assertIn("mensagem", com.data)

    def test_usuario_a_nao_le_usuario_b(self):
        outro = self.cliente.post(
            "/api/v1/auth/cadastro/",
            {"nome": "Bia", "email": "bia@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )
        self.cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        eu = self.cliente.get(f"/api/v1/auth/usuario/?id={outro.data['id']}")
        self.assertEqual(eu.status_code, 200)
        self.assertEqual(eu.data["email"], "ana@exemplo.com")

    def test_excluir_logico_mantem_linha(self):
        self.cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        resposta = self.cliente.post("/api/v1/auth/usuario/excluir/")
        self.assertEqual(resposta.status_code, 200)
        self.assertIn("mensagem", resposta.data)
        persistido = Usuario.todos.get(pk=self.id_ana)
        self.assertTrue(persistido.excluido)
        self.assertFalse(Usuario.objects.filter(pk=self.id_ana).exists())
