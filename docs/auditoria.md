# Auditoria e exclusão lógica

Invariante de **todo** o backend. Detalhe de campos em `docs/modelagem_de_dados.md`.

## Sem hard delete

Proibido `QuerySet.delete()`, `instance.delete()` que apague linha, `CASCADE` que remova histórico, truncate e SQL `DELETE`.

Exclusão visível ao usuário = **exclusão lógica**:

- `excluido_em` preenchido (UTC)
- `excluido_por` = `request.user` (quando houver usuário autenticado)
- Listagens e cálculos **ignoram** registros com `excluido_em` não nulo
- A linha permanece no Postgres para sempre

Exceções **não** existem para despesa, renda, cartão, investimento, usuário, etc. A tabela `RegistroAuditoria` não se exclui nem logicamente.

`DELETE` HTTP, se existir, só dispara exclusão lógica e responde como sucesso de exclusão (ex.: 204). Não remove o recurso do banco.

## Auditoria (append-only)

Toda mutação e eventos de autenticação geram um `RegistroAuditoria` que **nunca** é editado nem apagado:

| Campo | Conteúdo |
|---|---|
| `id` | UUID |
| `ocorrido_em` | UTC |
| `usuario` | quem fez (nulo só se anônimo, ex. tentativa de login) |
| `acao` | `criar`, `atualizar`, `excluir_logico`, `login`, `login_falha`, `sair`, `refresh`, `recuperacao_solicitada`, `recuperacao_confirmada`, `cadastro` |
| `recurso` | nome da entidade (`Usuario`, `Despesa`, …) |
| `recurso_id` | UUID afetado, se houver |
| `dados_antes` | JSON (sem senha/token) |
| `dados_depois` | JSON (sem senha/token) |
| `ip` | remoto, se disponível |
| `user_agent` | se disponível |

Senha, JWT e secrets **nunca** entram no JSON de auditoria (usar `"***"` ou omitir).

## Trilha na própria entidade

Além do registro:

- `criado_em` / `atualizado_em`
- `criado_por` / `atualizado_por` (FK `Usuario`, nulo só quando ainda não há usuário — ex. o próprio cadastro)
- `excluido_em` / `excluido_por`

## Testes obrigatórios

- `delete()` de domínio não reduz `count()` no banco (só some da listagem)
- Auditoria ganha uma linha em criar/atualizar/excluir lógico e nos eventos de auth
- Registro de auditoria não tem endpoint de DELETE
