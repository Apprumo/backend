# Modelagem de Dados

## Convenções

- UUID em todas as entidades
- created_at e updated_at obrigatórios
- Decimal para valores monetários
- UTC como padrão de data

---

## Entidades Principais

### Usuário

- id
- email
- senha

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