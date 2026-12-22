import hashlib

from rest_framework.throttling import AnonRateThrottle, SimpleRateThrottle


class LimitePedidoRecuperacao(AnonRateThrottle):
    scope = "recuperacao"


class LimiteConfirmacaoRecuperacao(AnonRateThrottle):
    scope = "recuperacao_confirmar"


class LimiteLoginPorIp(SimpleRateThrottle):
    """Tentativas de login por IP, mesmo que a requisição traga um token válido."""

    scope = "login"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


class LimiteLoginPorEmail(SimpleRateThrottle):
    """Tentativas por conta: segura ataque distribuído em vários IPs contra o mesmo e-mail."""

    scope = "login_email"

    def get_cache_key(self, request, view):
        email = str(request.data.get("email", "")).strip().lower()
        if not email:
            return None
        # O e-mail não fica legível no cache.
        ident = hashlib.sha256(email.encode("utf-8")).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": ident}

class LimiteCadastroPorIp(AnonRateThrottle):
    """Cadastros por IP: evita criação automatizada em massa de contas."""

    scope = "cadastro"

