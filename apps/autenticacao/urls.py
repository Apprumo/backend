from django.urls import path

from apps.autenticacao.views.cadastro import CadastroViewSet
from apps.autenticacao.views.login import LoginViewSet
from apps.autenticacao.views.preferencia_aparencia import PreferenciaAparenciaViewSet
from apps.autenticacao.views.preferencia_painel import PreferenciaPainelViewSet
from apps.autenticacao.views.recuperacao import RecuperacaoViewSet
from apps.autenticacao.views.refresh import RefreshViewSet
from apps.autenticacao.views.sair import SairViewSet
from apps.autenticacao.views.usuario import UsuarioViewSet

urlpatterns = [
    path(
        "auth/cadastro/",
        CadastroViewSet.as_view({"post": "create"}),
        name="auth-cadastro",
    ),
    path(
        "auth/login/",
        LoginViewSet.as_view({"post": "create"}),
        name="auth-login",
    ),
    path(
        "auth/refresh/",
        RefreshViewSet.as_view({"post": "create"}),
        name="auth-refresh",
    ),
    path(
        "auth/sair/",
        SairViewSet.as_view({"post": "create"}),
        name="auth-sair",
    ),
    path(
        "auth/usuario/",
        UsuarioViewSet.as_view({"get": "retrieve", "patch": "partial_update"}),
        name="auth-usuario",
    ),
    path(
        "auth/usuario/excluir/",
        UsuarioViewSet.as_view({"post": "excluir"}),
        name="auth-usuario-excluir",
    ),
    path(
        "auth/usuario/aparencia/",
        PreferenciaAparenciaViewSet.as_view(
            {"get": "retrieve", "patch": "partial_update"}
        ),
        name="auth-usuario-aparencia",
    ),
    path(
        "auth/usuario/painel/",
        PreferenciaPainelViewSet.as_view(
            {"get": "retrieve", "patch": "partial_update"}
        ),
        name="auth-usuario-painel",
    ),
    path(
        "auth/recuperacao/",
        RecuperacaoViewSet.as_view({"post": "create"}),
        name="auth-recuperacao",
    ),
    path(
        "auth/recuperacao/confirmar/",
        RecuperacaoViewSet.as_view({"post": "confirmar"}),
        name="auth-recuperacao-confirmar",
    ),
]
