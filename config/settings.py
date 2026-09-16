"""Configurações Django do Apprumo."""

import os
import sys
from datetime import timedelta
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _bool_env(nome, padrao="false"):
    return os.environ.get(nome, padrao).lower() in {"1", "true", "yes"}


def _lista_csv(nome, padrao=""):
    return [p.strip() for p in os.environ.get(nome, padrao).split(",") if p.strip()]


def _url_banco():
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        return url
    usuario = os.environ.get("DB_USER", "apprumo")
    senha = os.environ.get("DB_PASS", "apprumo")
    host = os.environ.get("DB_HOST", "localhost")
    porta = os.environ.get("DB_PORT", "5432")
    nome = os.environ.get("DB_NAME", "apprumo")
    return f"postgres://{usuario}:{senha}@{host}:{porta}/{nome}"


_rodando_teste = "pytest" in sys.modules or any("pytest" in arg for arg in sys.argv)

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "inseguro-apenas-desenvolvimento-local-chave-com-mais-de-32-bytes",
)
if len(SECRET_KEY) < 32:
    SECRET_KEY = SECRET_KEY + ("-" * (32 - len(SECRET_KEY)))
DEBUG = _bool_env("DJANGO_DEBUG", "true")
ALLOWED_HOSTS = _lista_csv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "drf_spectacular",
    "django_filters",
    "apps.comum",
    "apps.autenticacao",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
if not _rodando_teste:
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

if _rodando_teste:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        }
    }
else:
    DATABASES = {
        "default": dj_database_url.parse(
            _url_banco(),
            conn_max_age=600,
        )
    }

AUTH_USER_MODEL = "autenticacao.Usuario"

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

# Janela do PasswordResetTokenGenerator (padrão Django: 3 dias).
PASSWORD_RESET_TIMEOUT = 60 * 60

LANGUAGE_CODE = os.environ.get("DJANGO_LANGUAGE_CODE", "pt-br")
TIME_ZONE = os.environ.get("DJANGO_TIME_ZONE", "America/Sao_Paulo")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / os.environ.get("STATIC_ROOT", "staticfiles")
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / os.environ.get("MEDIA_ROOT", "uploads")
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

APP_URL = os.environ.get("APP_URL", "http://127.0.0.1:8000").rstrip("/")
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:4200").rstrip("/")
CORS_ALLOWED_ORIGINS = _lista_csv(
    "CORS_ALLOWED_ORIGINS",
    os.environ.get("FRONTEND_URL", "http://localhost:4200"),
)

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_FILTER_BACKENDS": ("django_filters.rest_framework.DjangoFilterBackend",),
    "EXCEPTION_HANDLER": "apps.comum.helpers.excecoes.tratar_excecao",
    "DEFAULT_THROTTLE_RATES": {
        "recuperacao": "5/hour",
        "recuperacao_confirmar": "20/hour",
    },
}
if _rodando_teste:
    REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {
        "recuperacao": "1000/min",
        "recuperacao_confirmar": "1000/min",
    }

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Apprumo API",
    "DESCRIPTION": "API de finanças pessoais (pt-BR).",
    "VERSION": "0.1.0",
}

_email_backend = os.environ.get(
    "EMAIL_BACKEND",
    "django.core.mail.backends.console.EmailBackend",
)
if _rodando_teste:
    _email_backend = "django.core.mail.backends.locmem.EmailBackend"
MAILERS = {"default": {"BACKEND": _email_backend}}
if "smtp" in _email_backend:
    MAILERS["default"]["OPTIONS"] = {
        "host": os.environ.get("EMAIL_HOST", "localhost"),
        "port": int(os.environ.get("EMAIL_PORT", "587")),
        "username": os.environ.get("EMAIL_HOST_USER", ""),
        "password": os.environ.get("EMAIL_HOST_PASSWORD", ""),
        "use_tls": _bool_env("EMAIL_USE_TLS", "true"),
        "use_ssl": _bool_env("EMAIL_USE_SSL", "false"),
    }
DEFAULT_FROM_EMAIL = os.environ.get(
    "DEFAULT_FROM_EMAIL",
    "Apprumo <noreply@localhost>",
)
