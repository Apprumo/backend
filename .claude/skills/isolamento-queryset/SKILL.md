---
name: isolamento-queryset
description: Garante ViewSet com filtro por usuario=request.user e rejeita usuario_id do cliente. Usar ao criar ou revisar endpoints autenticados.
---

# Isolamento no queryset

```python
# ViewSet
def get_queryset(self):
    return self.queryset.filter(usuario=self.request.user, excluido_em__isnull=True)


def perform_create(self, serializer):
    serializer.save(usuario=self.request.user)
```

- Não declare `usuario` como campo gravável no serializer de create/update.
- Exclusão: só lógica (`excluido_em`). Proibido `queryset.delete()`.
- Teste: `test_usuario_nao_acessa_recurso_de_outro` → 404/403.
- Exceção (despesas compartilhadas): só com regra em `docs/permissoes.md` e teste dos dois lados.
