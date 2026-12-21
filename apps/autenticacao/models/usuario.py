from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone

from apps.autenticacao.managers.usuario import (
    GerenciadorUsuario,
    GerenciadorUsuarioTodos,
)
from apps.comum.models.padrao import ModeloPadrao


class Usuario(ModeloPadrao, AbstractBaseUser, PermissionsMixin):
    nome = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    foto = models.ImageField(upload_to="perfis/", null=True, blank=True)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    # Sobe a cada encerramento geral de sessões (redefinir senha, excluir conta).
    # Todo JWT carrega a versão em que foi emitido; versão antiga é recusada na hora.
    versao_sessao = models.PositiveIntegerField(default=0, editable=False)

    objects = GerenciadorUsuario()
    todos = GerenciadorUsuarioTodos()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nome"]

    class Meta:
        verbose_name = "usuário"
        verbose_name_plural = "usuários"

    def __str__(self):
        return self.email

    def excluir_logicamente(self, por=None):
        agora = timezone.now()
        self.excluido = True
        self.excluido_em = agora
        self.excluido_por = por or self
        self.is_active = False
        self.save(
            update_fields=["excluido", "excluido_em", "excluido_por", "is_active"]
        )
