# Harness de IA (Cursor e Claude Code)

Convenções e fluxos do backend Apprumo. Constituição: `AGENTS.md`. Claude: `CLAUDE.md`.

Conversa, código, testes e mensagens: **português brasileiro**. Hospedagem: `docs/hospedagem.md`.

## Quem dispara o quê

| Peça | Quem dispara |
|---|---|
| Slash command (`/nova-feature`, …) | Você |
| Subagent (`backend-django`, …) | O assistente primário |
| Skill de portão/scaffold | O assistente, quando a tarefa casa |
| Rule | Automático ao editar arquivo |

Você não invoca subagent na mão.

## Caminho de ouro

```text
ideia        → /nova-feature ─┐
incremento   → /melhoria     ─┼→ /revisar → você decide o git
bug          → /analisa-bug  → /corrigir-bug ─┘
                 (só leitura)
```

| Comando | Quando |
|---|---|
| `/nova-feature` | Feature nova (auth, despesa, cartão, …) |
| `/melhoria` | Incremento em algo que já existe |
| `/analisa-bug` | Causa raiz; grava `docs/bugs/` |
| `/corrigir-bug` | Aplica a análise, com TDD |
| `/revisar` | Diff antes de mergear — sem commit/push/PR |

No Cursor, os mesmos nomes funcionam se as skills em `.claude/skills/` forem carregadas.

## Portões

Parar e pedir OK antes de:

- migration / model
- contrato HTTP (serializer, rota, OpenAPI)
- fórmula de saldo (`docs/calculos_financeiro.md`)

Git é decisão humana. `.env` não é lido nem editado pela IA (`permissions.deny`).

## Layout

- Rules Cursor: `.cursor/rules/`
- Rules Claude: `.claude/rules/`
- Skills (comandos + procedimentos): `.claude/skills/`
- Subagents: `.claude/agents/`
- Padrão CRUD (views, serializers, models, testes, enums): `docs/padrao_crud.md`
- Exclusão lógica / sem hard delete: `docs/auditoria.md`
- PLANs: `docs/plans/`
- Relatórios de bug: `docs/bugs/`
- Hospedagem: `docs/hospedagem.md`
- Frontend Angular: `docs/frontend.md`
- Jornadas (telas + API): `docs/jornadas.md`
- Auditoria reset de senha: `docs/auditoria_recuperacao_senha.md`
- Postgres local: `docs/desenvolvimento.md`
