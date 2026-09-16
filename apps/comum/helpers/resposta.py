from rest_framework.response import Response


def resposta_ok(mensagem, dados=None, status=200):
    corpo = dict(dados or {})
    corpo["mensagem"] = mensagem
    return Response(corpo, status=status)


def resposta_erro(mensagem, status, erros=None):
    corpo = {"mensagem": mensagem}
    if erros is not None:
        corpo["erros"] = erros
    return Response(corpo, status=status)
