# Apprumo backend — instruções para agentes

Backend de finanças pessoais: Python 3.12+, Django 6, DRF, PostgreSQL, JWT, Celery/Redis.
Toda regra de negócio vive neste backend. Não invente endpoint, campo ou fórmula ausentes dos docs.

## Idioma (pt-BR)

Tudo em português brasileiro: conversa com o humano, código (nomes de app, classe, função, campo, URL), comentários, mensagens de API/erro/admin, testes, commits e docs novos.
Exceções só da biblioteca: `request.user`, `settings`, `objects`, etc. O campo da entidade é `usuario`, nunca `user` / `user_id` no nosso modelo.
`LANGUAGE_CODE=pt-br`. Instantes no banco em UTC.

## Como trabalhar

1. Tarefa substantiva começa por `/nova-feature`, `/melhoria`, `/analisa-bug`, `/corrigir-bug` ou `/revisar`. Sem comando, siga o mesmo fluxo.
2. Antes de implementar, leia o doc da tabela abaixo. Se faltar regra, pergunte; não invente.
3. Não saia do MVP em `docs/roadmap.md` sem pedido explícito.
4. Git (commit/push/PR) só se o usuário pedir.
5. Responda sempre em pt-BR.

## Índice de docs

| Assunto | Arquivo |
|---|---|
| Apps e responsabilidades | `docs/arquitetura.md` |
| Isolamento e permissões | `docs/permissoes.md` |
| Regras de domínio | `docs/regras_negocio.md` |
| Fórmulas de saldo | `docs/calculos_financeiro.md` |
| Fluxos (criar, pagar, aportar) | `docs/fluxos_financeiros.md` |
| Jornadas (telas, rotas, campos) | `docs/jornadas.md` |
| Auditoria do reset de senha | `docs/auditoria_recuperacao_senha.md` |
| Contrato HTTP | `docs/api_rest.md` |
| Padrão (views, serializers, models, testes, enums) | `docs/padrao_crud.md` |
| UUID, Decimal, UTC, exclusão lógica | `docs/modelagem_de_dados.md` |
| Exclusão lógica | `docs/auditoria.md` |
| Hospedagem (Vercel + Postgres) | `docs/hospedagem.md` |
| Postgres local (sem Docker) | `docs/desenvolvimento.md` |
| Frontend Angular (contrato) | `docs/frontend.md` |
| Ordem de entrega | `docs/roadmap.md` |
| Harness de IA | `docs/ai.md` |

## Não negociável

- Tenant: filtrar por `usuario=request.user`. Nunca aceitar `usuario_id` / `user_id` no body.
- Dinheiro: `Decimal`, nunca `float`. Arredondamento: 2 casas, `ROUND_HALF_UP`.
- IDs UUID; datas UTC; trilha `criado_em` / `criado_por` na criação e `atualizado_em` / `atualizado_por` só na edição.
- Sem hard delete: só exclusão lógica (`excluido`). Trilha na entidade (`ModeloPadrao`). Logs com `logger` (`docs/auditoria.md`).
- Cálculos de saldo só em serviços do app `financeiro`, nunca em view/serializer.
- Reserva não é despesa; guardar dinheiro reduz saldo disponível.
- Exceção de isolamento: despesas explicitamente compartilhadas (`docs/permissoes.md`).

## Stack e layout

- Apps em `apps/` conforme `docs/arquitetura.md`. Um app por domínio.
- API: `views/`, `serializers/`, `helpers/` por recurso (`docs/padrao_crud.md`). `urls.py` na app.
- Configuração em `config/`. API em `/api/v1/` com rotas em português (`docs/api_rest.md`).
- Postgres via `DATABASE_URL` (local ou gerenciado). Este backend **não** vai para a Vercel — ver `docs/hospedagem.md`.
- Dependências em `requirements/`. Python `>=3.12` (alvo 3.13). Comandos do dia a dia: `make ajuda` (venv em `env/`).
- Testes da feature (isolamento + cálculo) na mesma mudança, não depois. Nomes `test_<comportamento_em_portugues>`.

## Portões — parar e pedir OK

- Migration / alteração de model.
- Contrato público (serializer, rota, schema OpenAPI).
- Fórmula em `docs/calculos_financeiro.md` ou serviço de saldo.

## Não fazer

- App “god” misturando cartão + despesa + reserva.
- Lógica financeira no cliente (Angular só chama a API e formata BRL).
- Queryset sem escopo de usuário “só neste endpoint”.
- Hard delete / `QuerySet.delete()` em entidade de domínio.
- Editar migration antiga; criar uma nova.
- Commitar `.env` ou secrets.
- Reescrever `docs/` sem pedido.
