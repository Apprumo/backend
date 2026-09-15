---
name: nova-feature
description: Fluxo ponta a ponta para funcionalidade nova no Apprumo (clarificação, PLAN, TDD, implementação). Invoke with /nova-feature.
disable-model-invocation: true
argument-hint: "[descrição da feature]"
---

# /nova-feature

Implemente **só depois** de clarificar e gravar o PLAN. Argumentos: `$ARGUMENTS`

## Passos

1. **Clarificar** — pergunte escopo, critérios e o que fica fora. Não planeje até o humano responder se houver ambiguidade de domínio.
2. **Ler docs** — `docs/arquitetura.md` (qual app), seção em `docs/regras_negocio.md`, `docs/api_rest.md`, `docs/modelagem_de_dados.md`. Se houver saldo/parcela/reserva: `docs/calculos_financeiro.md` e `docs/fluxos_financeiros.md`.
3. **Delegar** ao subagent `planejador` para gravar `docs/plans/PLAN-<slug>.md`.
4. **Aprovar PLAN** — mostre o caminho e espere OK.
5. **Portões** — se houver model/migration, contrato HTTP ou fórmula, acione `guarda-db-contrato` / `guarda-calculo-financeiro` e espere OK **antes** de editar.
6. **Implementar** via `backend-django`, TDD (isolamento + cálculo). Não saia de `docs/roadmap.md`.
7. Ao fim: o que mudou, testes rodados, portões pendentes. Não commit.

Não invente campo/endpoint ausente dos docs. Código, PLAN, testes e mensagens em pt-BR. Não publique esta API na Vercel.
