from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

gerador_token = PasswordResetTokenGenerator()


def montar_token(usuario):
    uid = urlsafe_base64_encode(force_bytes(str(usuario.pk)))
    token = gerador_token.make_token(usuario)
    return f"{uid}.{token}"


def decodificar_token(token_composto):
    try:
        uid, token = token_composto.split(".", 1)
        usuario_id = force_str(urlsafe_base64_decode(uid))
    except (ValueError, TypeError, AttributeError):
        return None, None
    from apps.autenticacao.models import Usuario

    usuario = Usuario.objects.filter(pk=usuario_id).first()
    if usuario is None or not gerador_token.check_token(usuario, token):
        return None, None
    return usuario, token


def enviar_email_recuperacao(usuario, token_composto):
    app_url = getattr(settings, "APP_URL", "http://127.0.0.1:8000")
    send_mail(
        subject="Apprumo — recuperação de senha",
        message=(
            "Use este token em POST /api/v1/auth/recuperacao/confirmar/\n"
            f"(API: {app_url})\n\n"
            f"{token_composto}\n"
        ),
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@localhost"),
        recipient_list=[usuario.email],
        fail_silently=False,
    )
