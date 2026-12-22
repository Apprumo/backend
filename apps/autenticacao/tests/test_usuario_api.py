from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from apps.autenticacao.models import Usuario

# PNG 1x1 de verdade, gerado com Pillow (`Image.new(...).save(..., format="PNG")`).
# O CRC do IDAT tem que bater: `ImageField` do Django chama `Image.verify()`,
# que confere o checksum de cada chunk — um PNG digitado à mão com o CRC
# errado passa no `Image.open().load()` simples, mas falha aqui com
# "arquivo não é uma imagem válida ou está corrompido".
PIXEL_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0\x00"
    b"\x00\x03\x01\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82"
)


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


class TesteEditarUsuarioApi(TestCase):
    def setUp(self):
        self.cliente = APIClient()
        cadastro = self.cliente.post(
            "/api/v1/auth/cadastro/",
            {"nome": "Ana", "email": "ana@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )
        self.id_ana = cadastro.data["id"]
        self.cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {cadastro.data['access']}")

    def test_patch_401_sem_token(self):
        sem_credenciais = APIClient()
        resposta = sem_credenciais.patch(
            "/api/v1/auth/usuario/", {"nome": "Outro"}, format="json"
        )
        self.assertEqual(resposta.status_code, 401)

    def test_patch_atualiza_nome_e_email(self):
        resposta = self.cliente.patch(
            "/api/v1/auth/usuario/",
            {"nome": "Ana Paula", "email": "ana.paula@exemplo.com"},
            format="json",
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["nome"], "Ana Paula")
        self.assertEqual(resposta.data["email"], "ana.paula@exemplo.com")
        persistido = Usuario.objects.get(pk=self.id_ana)
        self.assertEqual(persistido.nome, "Ana Paula")
        self.assertEqual(persistido.email, "ana.paula@exemplo.com")

    def test_patch_recusa_email_de_outro_usuario(self):
        self.cliente.post(
            "/api/v1/auth/cadastro/",
            {"nome": "Bia", "email": "bia@exemplo.com", "senha": "senha-segura-1"},
            format="json",
        )
        resposta = self.cliente.patch(
            "/api/v1/auth/usuario/", {"email": "bia@exemplo.com"}, format="json"
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("email", resposta.data["erros"])

    def test_patch_envia_foto(self):
        arquivo = SimpleUploadedFile("avatar.png", PIXEL_PNG, content_type="image/png")
        resposta = self.cliente.patch(
            "/api/v1/auth/usuario/", {"foto": arquivo}, format="multipart"
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertIsNotNone(resposta.data["foto"])
        persistido = Usuario.objects.get(pk=self.id_ana)
        self.assertTrue(persistido.foto.name)
        persistido.foto.delete(save=False)

    def test_patch_remove_foto(self):
        arquivo = SimpleUploadedFile("avatar.png", PIXEL_PNG, content_type="image/png")
        self.cliente.patch("/api/v1/auth/usuario/", {"foto": arquivo}, format="multipart")
        resposta = self.cliente.patch(
            "/api/v1/auth/usuario/", {"remover_foto": "true"}, format="multipart"
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertIsNone(resposta.data["foto"])
        persistido = Usuario.objects.get(pk=self.id_ana)
        self.assertFalse(persistido.foto)
