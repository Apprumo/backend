"""Categorias que toda conta já ganha ao ser criada (§3). O usuário pode renomear
ou excluir; elas não têm nada de especial depois de criadas."""

CATEGORIAS_PADRAO = (
    "Moradia",
    "Contas da casa",
    "Mercado",
    "Restaurantes e delivery",
    "Transporte",
    "Saúde",
    "Educação",
    "Lazer",
    "Assinaturas",
    "Compras",
    "Cuidados pessoais",
    "Outros",
)


def criar_categorias_padrao(usuario, modelo=None):
    """Cria as que faltam (sem diferenciar maiúsculas). Devolve quantas criou."""
    if modelo is None:
        from apps.financeiro.models import Categoria as modelo
    existentes = {
        nome.lower()
        for nome in modelo.objects.filter(usuario=usuario, excluido=False).values_list(
            "nome", flat=True
        )
    }
    novas = [
        modelo(usuario=usuario, nome=nome, criado_por=usuario)
        for nome in CATEGORIAS_PADRAO
        if nome.lower() not in existentes
    ]
    modelo.objects.bulk_create(novas)
    return len(novas)
