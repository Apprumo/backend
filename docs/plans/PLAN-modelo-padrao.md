# PLAN: modelo padrão, pastas e sem auditoria

## Objetivo

- Um arquivo por model, teste e enum.
- Classe abstrata `ModeloPadrao` com trilha de criação/edição/exclusão lógica (`excluido`).
- Remover `RegistroAuditoria` (manter `logger`).
- No create, só `criado_em` / `criado_por`.

## App

`apps/comum` (infra) e `apps/autenticacao`.

## Docs lidos

- `docs/padrao_crud.md`
- `docs/modelagem_de_dados.md`
- `docs/api_rest.md`
- `docs/auditoria.md`

## Fora de escopo

Novos endpoints. Mudança de payload da auth.

## Portões

- [x] DB / migration — **nova** `0002`: campo `excluido`, `atualizado_em` anulável, drop `RegistroAuditoria`
- [ ] Contrato HTTP — inalterado
- [ ] Fórmula financeira — não se aplica

Pedido do usuário: campos do model padrão, sem auditoria, create só com trilha de criação.

## Fases

### Fase 1

- [x] `ModeloPadrao` + managers
- [x] `Usuario` em `models/usuario.py`
- [x] Views sem `registrar_auditoria`; cadastro só `criado_por`
- [x] Testes por arquivo, sem auditoria
- [x] Docs/rules

## Critérios de aceite

- Cadastro deixa `atualizado_por` nulo
- `excluido=True` some da listagem e a linha permanece
- Sem `RegistroAuditoria`
- Suíte `apps/autenticacao` verde
