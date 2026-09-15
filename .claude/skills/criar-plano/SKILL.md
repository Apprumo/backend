---
name: criar-plano
description: Gera PLAN técnico (fases, TDD, portões) em docs/plans/. Use when planning a feature or writing PLAN-*.md before implementation.
---

# Criar PLAN

Grave `docs/plans/PLAN-<slug>.md` seguindo `docs/plans/README.md`.

Obrigatório no arquivo (pt-BR):

- Objetivo e app (`docs/arquitetura.md`)
- Docs lidos (paths)
- Fases → tasks; **testes primeiro** em cada fase
- Portões: DB / contrato HTTP / fórmula
- Critérios de aceite (isolamento + cálculo se couber)
- Fora de escopo (`docs/roadmap.md`)

Não implemente código neste skill. Não invente contrato fora de `docs/api_rest.md`.
