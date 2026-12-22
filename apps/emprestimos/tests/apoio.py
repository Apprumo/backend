"""Apoio dos testes de empréstimos (não é coletado pelo pytest)."""

from apps.financeiro.tests.apoio import API

URL = f"{API}/emprestimos/"


def criar_emprestimo(cliente, **campos):
    corpo = {
        "tipo": "concedido",
        "nome_contato": "Caio",
        "valor_total": "300.00",
        "data": "2099-05-10",
        **campos,
    }
    return cliente.post(URL, corpo, format="json")
