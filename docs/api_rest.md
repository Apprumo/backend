# API REST

Idioma: **pt-BR** (rotas, campos JSON, mensagens de erro). Prefixo `/api/v1/`.

## Base URL

`/api/v1/`

---

## Endpoints

### Autenticação

- `POST /auth/cadastro/`
- `POST /auth/login/`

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
