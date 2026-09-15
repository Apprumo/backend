# Modelagem de Dados

## Convenções

- Nomes de entidade e campo em **pt-BR** no código (`Despesa`, `usuario`, `data_vencimento`)
- UUID em todas as entidades
- Sem hard delete. Exclusão lógica: `excluido_em` / `excluido_por`. Detalhe em `docs/auditoria.md`
- Trilha na entidade: `criado_em`, `atualizado_em`, `criado_por`, `atualizado_por`
- `RegistroAuditoria` append-only (nunca atualiza nem apaga)
- Decimal para valores monetários
- UTC no banco; `LANGUAGE_CODE = pt-br`

---

## Entidades Principais

### Usuário

- id (UUID)
- nome
- email
- senha (hash; nunca em auditoria)
- criado_em, atualizado_em, criado_por, atualizado_por
- excluido_em, excluido_por

---

### Despesa

- usuário
- categoria
- valor
- data de vencimento
- status de pagamento

---

### Renda

- usuário
- valor
- tipo
- mês de referência

---

### Cartão de Crédito

- usuário
- limite
- dia de fechamento
- dia de vencimento

---

### Objetivo Financeiro

- usuário
- valor alvo
- valor atual
- status

---

### Planejamento

- usuário
- valor alvo
- valor atual
- status

---

### Investimento (ativo da carteira)

Fase 4. Entidade `Investimento`, campo `usuario`.

- nome
- tipo (`renda_fixa`, `acao`, `fii`, `tesouro`, `cripto`, `fundo`, `outro`)
- instituicao
- valor_aplicado
- valor_atual
- quantidade (opcional)
- data_aplicacao_inicial (opcional)
- status (`ativo`, `encerrado`)

### Movimentação de investimento

- investimento
- tipo (`aporte`, `resgate`, `atualizacao_valor`)
- valor
- data

### Registro de auditoria

Append-only. Sem exclusão lógica nem física. Ver `docs/auditoria.md`.

- usuario (opcional)
- acao
- recurso
- recurso_id
- dados_antes / dados_depois (JSON, sem segredos)
- ip
- user_agent
- ocorrido_em