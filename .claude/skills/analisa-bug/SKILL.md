---
name: analisa-bug
description: Investigação read-only de causa raiz. Invoke with /analisa-bug. Does not edit application code.
disable-model-invocation: true
argument-hint: "[sintoma]"
---

# /analisa-bug

Somente leitura de código. Argumentos: `$ARGUMENTS`

**Proibido:** Edit/Write em `apps/`, `config/`, migrations. Proibido rodar migrate.

1. Delegue `explorador` se precisar mapear.
2. Relatório com: sintoma, reprodução, causa em `arquivo:linha` (ou “ainda não há código — hipótese nos docs”), solução proposta, testes que devem falhar antes do fix.
3. **Grave** em `docs/bugs/BUG-<slug>.md` (não deixe só no chat — a sessão pode compactar).
4. Instrua: na **mesma** sessão rode `/corrigir-bug` apontando esse arquivo.

Não aplique a correção aqui.
