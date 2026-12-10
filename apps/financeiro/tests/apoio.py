"""Apoio dos testes do financeiro (não é coletado pelo pytest)."""

from django.utils import timezone
from rest_framework.test import APIClient

from apps.financeiro.models import Categoria

API = "/api/v1"


def cliente_autenticado(email, nome="Ana", com_categorias_padrao=False):
    """Conta nova. Sem `com_categorias_padrao`, as categorias padrão saem (exclusão
    lógica) para os testes começarem do zero."""
    cliente = APIClient()
    cadastro = cliente.post(
        f"{API}/auth/cadastro/",
        {"nome": nome, "email": email, "senha": "senha-segura-1"},
        format="json",
    )
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {cadastro.data['access']}")
    if not com_categorias_padrao:
        Categoria.objects.filter(usuario__email=email).update(
            excluido=True, excluido_em=timezone.now()
        )
    return cliente


def criar_categoria(cliente, nome="Mercado"):
    resposta = cliente.post(f"{API}/categorias/", {"nome": nome}, format="json")
    return resposta.data["id"]


def criar_despesa(cliente, categoria, **campos):
    corpo = {
        "descricao": "Compra",
        "valor": "10.00",
        "categoria": str(categoria),
        "forma_pagamento": "a_vista",
        "repeticao": "variavel",
        "data": "2099-05-10",
        **campos,
    }
    return cliente.post(f"{API}/despesas/", corpo, format="json")


def criar_renda(cliente, **campos):
    corpo = {
        "descricao": "Salário",
        "valor": "1000.00",
        "tipo": "fixa",
        "mes_referencia": "2099-05",
        **campos,
    }
    return cliente.post(f"{API}/rendas/", corpo, format="json")


def criar_cartao(cliente, **campos):
    """Cartão que fecha dia 5 e vence dia 12 (fatura vence no mesmo mês)."""
    corpo = {
        "nome": "Cartão Roxo",
        "final": "1234",
        "limite": "5000.00",
        "dia_fechamento": 5,
        "dia_vencimento": 12,
        **campos,
    }
    return cliente.post(f"{API}/cartoes/", corpo, format="json")
