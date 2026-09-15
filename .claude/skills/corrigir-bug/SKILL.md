---
name: corrigir-bug
description: Aplica correção a partir da análise de /analisa-bug, com TDD. Invoke with /corrigir-bug.
disable-model-invocation: true
argument-hint: "[arquivo docs/bugs opcional]"
---

# /corrigir-bug

Argumentos: `$ARGUMENTS`

1. Use a análise da sessão **ou** o arquivo em `docs/bugs/` (se `$ARGUMENTS` tiver caminho, leia-o).
2. Sem análise: pare e peça `/analisa-bug` primeiro. Não chute o fix.
3. Portões se o fix tocar model/contrato/fórmula — OK antes de editar.
4. TDD: escreva os testes que a análise listou (devem falhar) → implemente via `backend-django` → deixe-os verdes.
5. Rode a suíte do app afetado. Não commit.
