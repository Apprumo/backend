from django.db.models import Q

from apps.amigos.enums.tipos import SituacaoAmizade
from apps.amigos.models import Amizade


def do_usuario(usuario):
    """Amizades em que o usuário é um dos lados (convite por e-mail incluso)."""
    return Q(solicitante=usuario) | Q(convidado=usuario)


def amizades_aceitas(usuario):
    return (
        Amizade.objects.filter(do_usuario(usuario), situacao=SituacaoAmizade.ACEITA)
        .select_related("solicitante", "convidado")
        .order_by("criado_em")
    )


def buscar_amizade_aceita(usuario, pk):
    """Amizade aceita do usuário ou `None` (de outro usuário também → 404)."""
    return amizades_aceitas(usuario).filter(pk=pk).first()


def convites_recebidos(usuario):
    """Pendentes para o usuário: pelo id ou pelo e-mail (quem ainda não tinha conta)."""
    return (
        Amizade.objects.filter(situacao=SituacaoAmizade.PENDENTE)
        .filter(
            Q(convidado=usuario)
            | Q(convidado__isnull=True, email_convidado__iexact=usuario.email)
        )
        .exclude(solicitante=usuario)
        .select_related("solicitante")
    )


def outro_lado(amizade, usuario):
    if amizade.solicitante_id == usuario.pk:
        return amizade.convidado
    return amizade.solicitante


def pessoa(usuario):
    """O que um amigo vê do outro: só nome e e-mail (§7.1)."""
    return {"nome": usuario.nome, "email": usuario.email}
