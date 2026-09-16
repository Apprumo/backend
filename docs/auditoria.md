# Exclusão lógica

Invariante de **todo** o backend. Campos em `ModeloPadrao` (`docs/padrao_crud.md`, `docs/modelagem_de_dados.md`).

## Sem hard delete

Proibido `QuerySet.delete()`, `instance.delete()` que apague linha, `CASCADE` que remova histórico, truncate e SQL `DELETE`.

Exclusão visível ao usuário = **exclusão lógica**:

- `excluido=True`
- `excluido_em` preenchido (UTC)
- `excluido_por` = `request.user` (quando houver usuário autenticado)
- Listagens e cálculos **ignoram** registros com `excluido=True` (manager `objects`)
- A linha permanece no Postgres

Exceções **não** existem para despesa, renda, cartão, investimento, usuário, etc.

`DELETE` HTTP, se existir, só dispara exclusão lógica e responde como sucesso (200 com `mensagem`). Não remove o recurso do banco.

## Trilha na entidade

Não há tabela de auditoria. A trilha fica no próprio registro + logs da aplicação (`logger`).

- Na **criação**: só `criado_em` / `criado_por`
- Na **edição**: `atualizado_em` / `atualizado_por`
- Na **exclusão lógica**: `excluido`, `excluido_em`, `excluido_por`

## Testes obrigatórios

- `delete()` de domínio não reduz `count()` no banco (só some da listagem `objects`)
- Registro excluído tem `excluido=True` e continua em `todos`
