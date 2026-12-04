from apps.financeiro.models import Categoria, Despesa


def buscar_categoria(usuario, pk):
    """Categoria do usuário ou `None` (de outro usuário também é `None` → 404)."""
    return Categoria.objects.filter(usuario=usuario, pk=pk).first()


def categoria_em_uso(categoria):
    return Despesa.objects.filter(categoria=categoria).exists()
