---
name: scaffold-app-django
description: Cria um app Django no padrão Apprumo (apps/<nome>/, api, services, testes). Use when adding a new domain app from docs/arquitetura.md.
---

# Scaffold de app

Crie `apps/<nome>/` só se o nome existir em `docs/arquitetura.md`.

Estrutura mínima:

```text
apps/<nome>/
  __init__.py
  apps.py
  models.py
  admin.py
  services/
  api/
    serializers.py
    views.py
    urls.py
  tests/
```

- PK UUID, timestamps `criado_em`/`atualizado_em`/`excluido_em`, FKs `criado_por`/`atualizado_por`/`excluido_por` e `usuario` onde for entidade financeira.
- Nomes de módulo, classe e arquivo em pt-BR (`models.py` pode ficar; classes `Despesa`, `Renda`).
- Sem `Model.delete()` que apague linha. Auditoria em `docs/auditoria.md`.
- Não coloque cálculo de saldo aqui se o app não for `financeiro` — chame o serviço de lá.
- Registre em `INSTALLED_APPS` e `config` urls sob `/api/v1/` (rotas em português) quando o projeto Django existir.
- Sem lógica na primeira commit além do esqueleto, a menos que a tarefa peça o domínio.
