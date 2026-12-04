from apps.investimentos.models import Investimento


def buscar_investimento(usuario, pk):
    """Ativo do usuário ou `None` (de outro usuário também é `None` → 404)."""
    return Investimento.objects.filter(usuario=usuario, pk=pk).first()
