from apps.cartoes.models import Cartao


def buscar_cartao(usuario, pk):
    """Cartão do usuário ou `None` (de outro usuário também é `None` → 404)."""
    return Cartao.objects.filter(usuario=usuario, pk=pk).first()
