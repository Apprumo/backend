from apps.financeiro.models import Renda


def buscar_renda(usuario, pk):
    """Renda do usuário ou `None` (de outro usuário também é `None` → 404)."""
    return Renda.objects.filter(usuario=usuario, pk=pk).first()
