from rest_framework.views import exception_handler


def tratar_excecao(exc, context):
    resposta = exception_handler(exc, context)
    if resposta is None:
        return None

    dados = resposta.data
    if isinstance(dados, dict) and "mensagem" in dados:
        dados.pop("detail", None)
        resposta.data = dados
        return resposta

    if isinstance(dados, dict) and "detail" in dados:
        mensagem = str(dados.pop("detail"))
        dados["mensagem"] = mensagem
        resposta.data = dados
        return resposta

    if isinstance(dados, dict):
        resposta.data = {"mensagem": "Dados inválidos.", "erros": dados}
        return resposta

    resposta.data = {"mensagem": str(dados)}
    return resposta
