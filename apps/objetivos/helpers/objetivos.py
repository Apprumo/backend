from apps.objetivos.models import Objetivo


def buscar_objetivo(usuario, pk):
    """Objetivo do usuário ou `None` (de outro usuário também é `None` → 404)."""
    return Objetivo.objects.filter(usuario=usuario, pk=pk).first()


def objetivos_por_id(usuario, ids):
    """`{id: objetivo}` só com os do usuário; ids de outros ficam de fora."""
    return {o.pk: o for o in Objetivo.objects.filter(usuario=usuario, pk__in=list(ids))}
