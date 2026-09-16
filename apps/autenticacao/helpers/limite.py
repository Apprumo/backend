from rest_framework.throttling import AnonRateThrottle


class LimitePedidoRecuperacao(AnonRateThrottle):
    scope = "recuperacao"


class LimiteConfirmacaoRecuperacao(AnonRateThrottle):
    scope = "recuperacao_confirmar"
