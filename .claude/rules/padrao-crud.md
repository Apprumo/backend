---
paths: "**/views/**/*.py,**/serializers/**/*.py,**/models/**/*.py,**/tests/**/*.py,**/enums/**/*.py"
---

# Padrão por arquivo

Siga `docs/padrao_crud.md`.

- Um arquivo por recurso em `views/`, `serializers/`, `models/`, `tests/`, `enums/`.
- Model herda `ModeloPadrao`. Create só `criado_por`.
- Sem `queryset` na view. Sem `fields = '__all__'`.
- Sem tabela de auditoria; `logger` nas operações.
