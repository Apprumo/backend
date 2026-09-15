# API REST

Idioma: **pt-BR** (rotas, campos JSON, mensagens de erro). Prefixo `/api/v1/`.

Views e serializers novos seguem `docs/padrao_crud.md` (arquivo por recurso, ViewSet sem `queryset`, `fields` explícito).

`DELETE` HTTP, quando existir, é **exclusão lógica** (`docs/auditoria.md`). O registro permanece no banco.

## Base URL

`/api/v1/`

---

## Endpoints

### Autenticação

- `POST /auth/cadastro/` — body: `nome`, `email`, `senha` → 201 com `id`, `nome`, `email`, `access`, `refresh`
- `POST /auth/login/` — body: `email`, `senha` → 200 com `access`, `refresh`
- `POST /auth/refresh/` — body: `refresh` → 200 com `access` e `refresh` (rotação; o anterior vai à blacklist)
- `POST /auth/sair/` — body: `refresh` → 204
- `GET /auth/usuario/` — Bearer → 200 com `id`, `nome`, `email`, `criado_em`
- `POST /auth/usuario/excluir/` — Bearer → 204 (exclusão lógica)
- `POST /auth/recuperacao/` — body: `email` → 204 sempre
- `POST /auth/recuperacao/confirmar/` — body: `token`, `nova_senha` → 204 ou 400

`usuario` / `usuario_id` nunca são aceitos no body. Senha não retorna no JSON.

### Despesas

- `GET /despesas/`
- `POST /despesas/`

### Categorias

- `GET /categorias/`
- `POST /categorias/`

### Rendas

- `GET /rendas/`
- `POST /rendas/`

### Cartões

- `GET /cartoes/`
- `POST /cartoes/`

### Investimentos (Fase 4 — fora do MVP)

- `GET /investimentos/`
- `POST /investimentos/`
- `GET /investimentos/demonstrativo/` — totais, rentabilidade e distribuição (somente leitura)

Movimentações (aporte, resgate, atualização de valor) no recurso do ativo, em pt-BR. Sem `usuario` no payload. Regras em `docs/regras_negocio.md` §12.

Campos do payload em português (`valor`, `data_vencimento`, `usuario` nunca enviado pelo cliente — vem de `request.user`).
