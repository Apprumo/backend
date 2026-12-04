from urllib.parse import quote, unquote

from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import EmailMultiAlternatives
from django.utils.encoding import force_bytes, force_str
from django.utils.html import escape
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

gerador_token = PasswordResetTokenGenerator()


def montar_token(usuario):
    uid = urlsafe_base64_encode(force_bytes(str(usuario.pk)))
    token = gerador_token.make_token(usuario)
    return f"{uid}.{token}"


def normalizar_token(token_composto):
    token = unquote((token_composto or "").strip())
    token = "".join(token.split())
    token = token.replace("=", "")
    if token.startswith("3D") and "." in token[2:]:
        token = token[2:]
    return token


def decodificar_token(token_composto):
    token_composto = normalizar_token(token_composto)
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


def montar_link_redefinicao(token_composto):
    token_url = quote(token_composto, safe=".-_")
    return f"{settings.FRONTEND_URL}/recuperar/nova#token={token_url}"


def enviar_email_recuperacao(usuario, token_composto):
    link = montar_link_redefinicao(token_composto)
    nome = escape(usuario.nome)
    texto = (
        f"Olá, {usuario.nome}.\n\n"
        "Para cadastrar uma nova senha no Apprumo, use o botão do e-mail "
        "HTML ou abra o endereço abaixo em uma linha só:\n"
        f"{link}\n\n"
        "Se você não pediu isso, ignore este e-mail."
    )
    html = (
        f"<p>Olá, {nome}.</p>"
        f'<p><a href="{escape(link)}">Cadastrar nova senha</a></p>'
        "<p>Se você não pediu isso, ignore este e-mail.</p>"
    )
    mensagem = EmailMultiAlternatives(
        subject="Apprumo — redefinição de senha",
        body=texto,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[usuario.email],
    )
    mensagem.attach_alternative(html, "text/html")
    mensagem.send()


def enviar_email_senha_alterada(usuario):
    """Avisa o dono da conta: se não foi ele, sabe na hora que precisa agir."""
    link = f"{settings.FRONTEND_URL}/recuperar"
    nome = escape(usuario.nome)
    texto = (
        f"Olá, {usuario.nome}.\n\n"
        "A senha da sua conta no Apprumo acabou de ser alterada e todas as "
        "sessões abertas foram encerradas.\n\n"
        "Se não foi você, redefina a senha agora:\n"
        f"{link}"
    )
    html = (
        f"<p>Olá, {nome}.</p>"
        "<p>A senha da sua conta no Apprumo acabou de ser alterada e todas as "
        "sessões abertas foram encerradas.</p>"
        f'<p>Se não foi você, <a href="{escape(link)}">redefina a senha agora</a>.</p>'
    )
    mensagem = EmailMultiAlternatives(
        subject="Apprumo — sua senha foi alterada",
        body=texto,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[usuario.email],
    )
    mensagem.attach_alternative(html, "text/html")
    mensagem.send()
