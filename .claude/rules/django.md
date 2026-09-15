---
paths: "**/*.py"
---

# Django / DRF

- Apps em `apps/<dominio>/` (ver `docs/arquitetura.md`). Não criar app genérico.
- API prefixo `/api/v1/`, rotas e schemas em pt-BR (`docs/api_rest.md`). JWT. ViewSets: `IsAuthenticated`.
- Camadas: model → `serializers/<recurso>.py` → `views/<recurso>.py` (sem `queryset`; filtro `usuario=request.user` no método) → `services/` para regra → teste. Padrão: `docs/padrao_crud.md`.
- OpenAPI via drf-spectacular (textos em pt-BR). Filtros via django-filter, restritos ao usuário.
- UUID PK; `criado_em` / `atualizado_em` / `criado_por` / `atualizado_por`; exclusão lógica (`excluido_em`); DateTime em UTC; `LANGUAGE_CODE=pt-br`.
- Proibido apagar linha de domínio. Exclusão lógica (`docs/auditoria.md`). Sem tabela de auditoria; usar `logger`.
- Lógica financeira não fica em serializer `validate_*` além de invariantes de campo.
- Celery para geração de parcelas, recálculo e jobs — payload mínimo (IDs). Worker não roda na Vercel.
