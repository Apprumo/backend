# Modelagem de Dados

## Convenções

- Nomes de entidade e campo em **pt-BR** no código (`Despesa`, `usuario`, `data_vencimento`)
- UUID em todas as entidades
- `criado_em` e `atualizado_em` obrigatórios
- Decimal para valores monetários
- UTC no banco; `LANGUAGE_CODE = pt-br`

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