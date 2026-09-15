# Modelagem de Dados

## Convenções

- Nomes de entidade e campo em **pt-BR** no código (`Despesa`, `usuario`, `data_vencimento`)
- UUID em todas as entidades
- Sem hard delete. Exclusão lógica: `excluido`, `excluido_em`, `excluido_por`. Detalhe em `docs/auditoria.md`
- Trilha na entidade (`ModeloPadrao`): `criado_em` / `criado_por` na criação; `atualizado_em` / `atualizado_por` só na edição
- Decimal para valores monetários
- UTC no banco; `LANGUAGE_CODE = pt-br`

---

## Entidades Principais

### Usuário

- id (UUID)
- nome
- email
- senha (hash; nunca na API)
- criado_em, criado_por (na criação)
- atualizado_em, atualizado_por (só na edição)
- excluido, excluido_em, excluido_por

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
