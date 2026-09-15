---
name: scaffold-app-django
description: Cria um app Django no padrão Apprumo (apps/<nome>/, views, serializers, models, tests). Use when adding a new domain app from docs/arquitetura.md.
---

# Scaffold de app

Crie `apps/<nome>/` só se o nome existir em `docs/arquitetura.md`.

Estrutura mínima (`docs/padrao_crud.md`):

```text
apps/<nome>/
  __init__.py
  apps.py
  admin.py
  urls.py
  views/
    __init__.py
  serializers/
    __init__.py
  models/
    __init__.py
  enums/
    __init__.py
  helpers/
    __init__.py
  services/
  tests/
    __init__.py
```

- Um arquivo por recurso em cada pasta. Sem `models.py` / `views.py` / `serializers.py` na raiz.
- Model herda `ModeloPadrao` (`apps.comum.models.padrao`).
- View: `class NomeViewSet(viewsets.ViewSet, generics.GenericAPIView)` — sem `queryset`.
- Serializer: lista explícita de `fields`. Proibido `'__all__'`.
- Testes em `tests/test_<recurso>.py`. Enums em `enums/<nome>.py`.
- Nomes em pt-BR. Sem hard delete (`docs/auditoria.md`).
- Não coloque cálculo de saldo aqui se o app não for `financeiro`.
- Registre em `INSTALLED_APPS` e `config` urls sob `/api/v1/`.
- Sem lógica na primeira commit além do esqueleto, a menos que a tarefa peça o domínio.
