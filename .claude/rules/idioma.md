---
paths: "**/*.{py,md}"
---

# Idioma pt-BR

Tudo em português brasileiro: identificadores, comentários, mensagens, testes, OpenAPI, PLAN, conversa.

```python
# ERRADO
class Expense(models.Model):
    user = models.ForeignKey(...)
    due_date = models.DateField()


# CERTO
class Despesa(models.Model):
    usuario = models.ForeignKey(...)
    data_vencimento = models.DateField()
```

- URLs: `/api/v1/despesas/`, não `/expenses/` (`docs/api_rest.md`).
- Testes: `test_usuario_nao_acessa_despesa_de_outro`.
- Mensagens de validação e erro em pt-BR. `LANGUAGE_CODE = "pt-br"`.
- APIs do Django (`request.user`, `get_queryset`) permanecem em inglês — o nosso campo é `usuario`.
