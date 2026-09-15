---
name: isolamento-queryset
description: Garante ViewSet com filtro por usuario=request.user e rejeita usuario_id do cliente. Usar ao criar ou revisar endpoints autenticados.
---

# Isolamento no queryset

Não declare `queryset` na classe (`docs/padrao_crud.md`). Filtre **dentro** do método:

```python
def list(self, request):
    despesas = Despesa.objects.filter(usuario=request.user)


def retrieve(self, request, pk=None):
    despesa = Despesa.objects.filter(pk=pk, usuario=request.user).first()


def create(self, request):
    serializer = self.get_serializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)
    serializer.save(usuario=request.user, criado_por=request.user)
```

- Não declare `usuario` como campo gravável no serializer de create/update.
- Exclusão: só lógica (`excluido_em`). Proibido `QuerySet.delete()`.
- Teste: `test_usuario_nao_acessa_recurso_de_outro` → 404/403.
- Exceção (despesas compartilhadas): só com regra em `docs/permissoes.md` e teste dos dois lados.
