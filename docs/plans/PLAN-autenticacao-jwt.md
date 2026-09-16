# PLAN: autenticação JWT

## Objetivo

Permitir cadastro completo, login, renovação de token, logout (blacklist), consulta do usuário autenticado e recuperação de senha. Primeiro item do MVP (`docs/roadmap.md`).

Toda mutação e evento de auth geram `RegistroAuditoria` append-only. Usuário **não** é apagado do banco (exclusão lógica). `docs/auditoria.md`.

## App

`apps/autenticacao/` (`docs/arquitetura.md`)

Modelo customizado `Usuario` (`AUTH_USER_MODEL`), UUID, `email` como identificador de login. Campos: `nome`, senha (hash), trilha (`criado_em`, `atualizado_em`, `criado_por`, `atualizado_por`, `excluido_em`, `excluido_por`). Sem username.

## Docs lidos

- `docs/arquitetura.md` (app autenticacao)
- `docs/api_rest.md` (hoje só cadastro/login; este PLAN amplia o contrato)
- `docs/modelagem_de_dados.md`
- `docs/auditoria.md`
- `docs/permissoes.md`
- `docs/roadmap.md` (MVP: autenticação)

## Contrato HTTP proposto (prefixo `/api/v1/`)

| Método | Rota | Auth | Body | Resposta |
|---|---|---|---|---|
| POST | `/auth/cadastro/` | não | `nome`, `email`, `senha` | 201: `mensagem` + `id`, `nome`, `email`, `criado_em`, `access`, `refresh` |
| POST | `/auth/login/` | não | `email`, `senha` | 200: `mensagem`, `access`, `refresh` |
| POST | `/auth/refresh/` | não | `refresh` | 200: `mensagem`, `access` e `refresh` (rotação) |
| POST | `/auth/sair/` | não | `refresh` | 200: `mensagem`; token na blacklist |
| GET | `/auth/usuario/` | Bearer | — | 200: `mensagem`, `id`, `nome`, `email`, `criado_em` |
| POST | `/auth/recuperacao/` | não | `email` | 200 + e-mail com link do front; 404 se o e-mail não existir |
| POST | `/auth/recuperacao/confirmar/` | não | `token`, `nova_senha` | 200: `mensagem` ou 400 |
| POST | `/auth/usuario/excluir/` | Bearer | — | 200: `mensagem`; exclusão lógica; JWT na blacklist |

Toda resposta JSON tem `mensagem`. Sem 204.

Não há `DELETE` físico. Login de usuário com `excluido_em` preenchido → 401.

Chaves `access` e `refresh` ficam em inglês (Simple JWT / JWT). Demais campos e mensagens de erro em pt-BR. Senha e tokens **não** vão para `dados_antes` / `dados_depois` da auditoria.

E-mail de recuperação: link `{FRONTEND_URL}/recuperar/nova?token=...`. Destino do envio: `EMAIL_BACKEND` (console no terminal; smtp na caixa). Produção: `DJANGO_DEBUG=false` e SMTP.

## Fora de escopo

- Despesas, rendas, restante do MVP
- Social login, 2FA, verificação de e-mail no cadastro
- Investimentos (Fase 4)
- Frontend Angular
- Endpoint de listagem pública da auditoria (fica no banco; consulta admin/interno nesta fase)

## Portões

- [x] DB / migration — `Usuario` + `RegistroAuditoria` + Simple JWT blacklist
- [x] Contrato HTTP — rotas acima; atualizar `docs/api_rest.md` e `docs/modelagem_de_dados.md`
- [x] Fórmula financeira — não se aplica

## Fases

### Fase 1 — projeto, modelo e auditoria

Tasks (testes primeiro):

- [x] teste: `AUTH_USER_MODEL` é `autenticacao.Usuario`; PK UUID; login por e-mail
- [x] teste: `Usuario.objects` padrão omite `excluido_em` preenchido; linha continua no banco após exclusão lógica
- [x] teste: criar usuário gera `RegistroAuditoria` sem campo senha
- [x] app `autenticacao`, settings (pt-br, JWT, CORS, Postgres, argon2), `AUTH_USER_MODEL`
- [x] migration nova (não editar migration antiga)

### Fase 2 — cadastro e login

Tasks (testes primeiro):

- [ ] teste: cadastro 201 com nome/email; senha não volta no JSON; e-mail duplicado 400
- [ ] teste: login 200 com `access` e `refresh`; senha errada 401; auditoria `login` / `login_falha`
- [ ] teste: body ignora `usuario_id` / `id` se o cliente enviar
- [ ] teste: usuário excluído logicamente não autentica
- [ ] serializers/views/rotas

### Fase 3 — refresh, sair, usuário autenticado, exclusão lógica

Tasks (testes primeiro):

- [ ] teste: refresh válido devolve `access`; refresh na blacklist falha
- [ ] teste: `GET /auth/usuario/` 401 sem token; 200 só os dados do `request.user`
- [ ] teste: usuário A não lê dados de B
- [ ] teste: `POST /auth/usuario/excluir/` preenche `excluido_em`; `Usuario` ainda existe na tabela; auditoria `excluir_logico`
- [ ] blacklist + views

### Fase 4 — recuperação de senha

Tasks (testes primeiro):

- [ ] teste: `POST /auth/recuperacao/` 200 + e-mail com link do front; 404 se o e-mail não existir
- [ ] teste: confirmar com token válido troca a senha; token inválido 400; auditoria sem senha
- [ ] envio de e-mail (console) com token; confirmar

### Fase 5 — docs e suíte

- [ ] atualizar `docs/api_rest.md` (rotas desta feature)
- [ ] `make teste` no app `autenticacao`

## Critérios de aceite

- Cadastro com `nome`, `email`, `senha`; JWT no cadastro e no login
- Refresh e logout com blacklist
- `GET /auth/usuario/` autenticado, sem `usuario_id` no query/body
- Recuperação: 404 se o e-mail não existir; 200 envia link do front
- Nenhum `DELETE` SQL de `Usuario`; exclusão lógica + auditoria de cadastro, login, falha, sair, refresh, recuperação e exclusão
- Mensagens e código em pt-BR
- Nenhum cálculo financeiro
