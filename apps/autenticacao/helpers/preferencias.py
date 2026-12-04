from apps.autenticacao.helpers.painel import (
    padrao,
    validar_grafico_carteira,
    validar_quadros,
    validar_resumo,
)
from apps.autenticacao.models import PreferenciaAparencia, PreferenciaPainel


def aparencia_do_usuario(usuario):
    """A salva ou, sem nenhuma, uma não salva com o padrão (sistema, azul)."""
    salva = PreferenciaAparencia.objects.filter(usuario=usuario).first()
    return salva or PreferenciaAparencia(usuario=usuario)


def painel_salvo(usuario):
    return PreferenciaPainel.objects.filter(usuario=usuario).first()


def painel_para_exibir(usuario):
    """O painel salvo; se não houver ou não for mais válido, o padrão (§14.5)."""
    salvo = painel_salvo(usuario)
    if salvo is None:
        return PreferenciaPainel(usuario=usuario, **padrao())
    try:
        validar_quadros(salvo.quadros)
        validar_resumo(salvo.resumo)
        validar_grafico_carteira(salvo.grafico_carteira)
    except ValueError:
        return PreferenciaPainel(
            usuario=usuario,
            atualizado_em=salvo.atualizado_em,
            **padrao(),
        )
    return salvo
