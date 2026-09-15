---
name: melhoria
description: Incremento sobre comportamento já existente no Apprumo. Invoke with /melhoria. Not for large new features.
disable-model-invocation: true
argument-hint: "[o que melhorar]"
---

# /melhoria

Escopo menor que `/nova-feature`. Argumentos: `$ARGUMENTS`

1. Localize o comportamento atual (delegue `explorador` se o código já existir).
2. Leia só os docs da fatia. Pergunte clarificação **somente** se mudar regra financeira, contrato ou isolamento.
3. PLAN curto em `docs/plans/PLAN-<slug>.md` (via `planejador` ou direto se for trivial: 1 fase, poucas tasks).
4. Portões DB/contrato/fórmula se aplicável — OK antes de editar.
5. TDD via `backend-django`. Não expandir para feature nova (isso é `/nova-feature`).
6. Não commit.
