---
paths: "**/*.py"
---

# Segurança

- Sempre `request.user` (Django) gravado em `usuario`. Nunca persistir `usuario_id` / `user_id` do body/query.
- Queryset autenticado: `Model.objects.filter(usuario=self.request.user)`.
- Exceção: despesas explicitamente compartilhadas — ver `docs/permissoes.md`.
- Não logar senha, token JWT nem payload completo de transação.
- Tasks Celery recebem IDs e revalidam o dono no worker.
- Não commitar `.env`, chaves ou dumps. Settings via env (`.env.example`).
- Não editar migration já aplicada; criar uma nova.
- Git commit/push só com pedido explícito do usuário.
