---
paths: "**/*.py"
---

# Isolamento de dados

Cada entidade financeira pertence a um usuário. Um usuário não lê, edita nem apaga dado de outro.

```python
# ERRADO
Expense.objects.filter(id=expense_id)
serializer.save()  # usuario_id no payload

# CERTO (dentro do método da view; sem queryset na classe)
Despesa.objects.filter(id=despesa_id, usuario=request.user)
serializer.save(usuario=request.user)
```

Teste obrigatório em todo endpoint autenticado: usuário A recebe 404/403 no recurso de B.
