@AGENTS.md

# Claude Code — orquestração

## 0. Quem dispara o quê

- Você (humano) invoca slash commands: `/nova-feature`, `/melhoria`, `/analisa-bug`, `/corrigir-bug`, `/revisar`.
- O assistente primário planeja e delega. Só ele usa a ferramenta Agent.
- Subagents **não** invocam subagents. O humano **não** invoca subagent na mão.
- Skills de portão/scaffold disparam sozinhas quando a tarefa casa.
- Rules em `.claude/rules/` aplicam-se ao editar arquivos relevantes.

Subagents: `planejador`, `backend-django`, `explorador` (read-only), `code-reviewer` (read-only).

## 1. Caminho de ouro

```text
ideia        → /nova-feature ─┐
incremento   → /melhoria     ─┼→ /revisar → humano decide git
bug          → /analisa-bug  → /corrigir-bug ─┘
                 (read-only)
```

Texto livre e **todas** as respostas em pt-BR. Roteie para o mesmo fluxo. Detalhes em `docs/ai.md`.

## 2. Portões (não contornar)

Antes de Editar/Write em migration, model, serializer público, rota ou fórmula de saldo:

1. Acione a skill de guarda correspondente.
2. Mostre impacto (apps, testes, contrato).
3. Espere OK explícito do usuário.

## 3. Git e secrets

Não rode `git commit`, `git push` nem abra PR a menos que o usuário peça nesta mensagem.
Não leia nem edite `.env`. Use `.env.example`.

## 4. TDD

Implementação: teste que deve falhar (isolamento e/ou cálculo) → código → suíte do app afetado.
`/analisa-bug` não edita código nem grava fora de `docs/bugs/`.

## 5. Idioma e hospedagem

Código, comentários, mensagens, testes e PLAN em pt-BR (`AGENTS.md`).
Não gere `vercel.json` nem adapter serverless para este Django. API + Celery + Redis em processo longo; Postgres gerenciado à parte. `docs/hospedagem.md`.
Frontend: Angular 22 em outro repositório (`docs/frontend.md`); não misture app Angular neste backend.
