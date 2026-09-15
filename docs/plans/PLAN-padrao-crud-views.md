# PLAN: padrão CRUD de views e serializers

## Objetivo

Adotar o padrão obrigatório de ViewSet + arquivo por recurso (`views/`, `serializers/`, `helpers/`) e refatorar `apps/autenticacao` sem mudar o contrato HTTP.

## App

`apps/autenticacao`

## Docs lidos

- `docs/api_rest.md`
- `docs/arquitetura.md`
- `docs/permissoes.md`
- `docs/auditoria.md`

## Fora de escopo

Novos endpoints, mudança de payload, apps ainda não criados (`docs/roadmap.md`).

## Portões

- [ ] DB / migration — sem mudança
- [ ] Contrato HTTP — **inalterado** (mesmas rotas, status e campos)
- [ ] Fórmula financeira — não se aplica

## Fases

### Fase 1

- [x] Documentar em `docs/padrao_crud.md`
- [x] Testes existentes de autenticação continuam sendo o contrato
- [x] Refatorar views/serializers para o padrão
- [x] Atualizar scaffold, rules e skills

## Critérios de aceite

- Suíte `apps/autenticacao` verde
- Nenhum `views.py` / `serializers.py` único na raiz da app
- Sem `fields = '__all__'`
- Sem `queryset` na classe da view
- Isolamento: `GET /auth/usuario/` ignora `id`/`usuario_id` do cliente
