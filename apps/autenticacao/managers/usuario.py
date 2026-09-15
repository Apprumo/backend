from django.contrib.auth.base_user import BaseUserManager

from apps.comum.managers.padrao import QuerySetPadrao


class GerenciadorUsuario(BaseUserManager.from_queryset(QuerySetPadrao)):
    use_in_migrations = True

    def get_queryset(self):
        return super().get_queryset().filter(excluido=False)

    def create_user(self, email, nome, password=None, **extra):
        if not email:
            raise ValueError("O e-mail é obrigatório.")
        if not nome:
            raise ValueError("O nome é obrigatório.")
        email = self.normalize_email(email)
        usuario = self.model(email=email, nome=nome, **extra)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_superuser(self, email, nome, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("is_active", True)
        if extra.get("is_staff") is not True:
            raise ValueError("Superusuário precisa is_staff=True.")
        if extra.get("is_superuser") is not True:
            raise ValueError("Superusuário precisa is_superuser=True.")
        return self.create_user(email, nome, password, **extra)


class GerenciadorUsuarioTodos(BaseUserManager.from_queryset(QuerySetPadrao)):
    use_in_migrations = True

    def get_queryset(self):
        return super().get_queryset()
