---
paths: "**/views/**/*.py,**/serializers/**/*.py"
---

# Padrão CRUD

Siga `docs/padrao_crud.md`.

- Um arquivo por recurso em `views/` e `serializers/`. Sem `views.py` na raiz.
- `class NomeViewSet(viewsets.ViewSet, generics.GenericAPIView)`.
- Sem `queryset` na classe. Filtrar `usuario=request.user` no método.
- `@extend_schema` em todo endpoint. Logger no módulo.
- Serializer: `fields` explícito. Proibido `'__all__'`.
- Auth: JWT + Session. `@action` só fora do CRUD.
