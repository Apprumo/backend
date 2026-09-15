---
name: guarda-db-contrato
description: Portão antes de migration, model, serializer público, rota ou schema OpenAPI. Use when changing database schema or public HTTP contract.
---

# Portão DB / contrato

**Pare. Não edite ainda.**

1. Liste arquivos/APIs que mudam e quem consome (`/api/v1/`, serializers, spectacular).
2. Diga se quebra cliente: campo removido/renomeado, tipo, status code.
3. Isolation: a mudança ainda filtra por `request.user`?
4. Peça OK explícito. Só depois crie **nova** migration (não edite migration antiga).

Se o usuário recusar, não altere schema nem contrato.
