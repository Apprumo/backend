from django.conf import settings
from django.test import TestCase

from apps.autenticacao.excecoes import ExclusaoFisicaProibida
from apps.autenticacao.models import Usuario


class TesteModeloUsuario(TestCase):
    def test_auth_user_model_e_uuid_com_email(self):
        self.assertEqual(settings.AUTH_USER_MODEL, "autenticacao.Usuario")
        usuario = Usuario.objects.create_user(
            email="ana@exemplo.com",
            nome="Ana",
            password="senha-segura-1",
        )
        self.assertEqual(usuario.USERNAME_FIELD, "email")
        self.assertTrue(usuario.id)
        self.assertEqual(len(str(usuario.id)), 36)
        self.assertIsNone(usuario.atualizado_por)
        self.assertIsNone(usuario.atualizado_em)
        self.assertFalse(usuario.excluido)

    def test_queryset_omite_excluido_mas_linha_permanece(self):
        usuario = Usuario.objects.create_user(
            email="bia@exemplo.com",
            nome="Bia",
            password="senha-segura-1",
        )
        pk = usuario.pk
        usuario.excluir_logicamente()
        self.assertFalse(Usuario.objects.filter(pk=pk).exists())
        self.assertTrue(Usuario.todos.filter(pk=pk).exists())
        persistido = Usuario.todos.get(pk=pk)
        self.assertTrue(persistido.excluido)
        self.assertIsNotNone(persistido.excluido_em)

    def test_delete_fisico_e_proibido(self):
        usuario = Usuario.objects.create_user(
            email="carlos@exemplo.com",
            nome="Carlos",
            password="senha-segura-1",
        )
        with self.assertRaises(ExclusaoFisicaProibida):
            usuario.delete()
        self.assertTrue(Usuario.todos.filter(pk=usuario.pk).exists())
