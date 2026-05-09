# Arquitetura do Backend

## Objetivo

O backend do Apprumo será responsável por centralizar toda a lógica financeira do sistema.

Toda regra de negócio deve existir exclusivamente no backend.

---

# Estrutura do Projeto

```text
backend/
│
├── apps/
│   ├── autenticacao/
│   ├── financeiro/
│   ├── cartoes/
│   ├── parcelamentos/
│   ├── objetivos/
│   ├── reservas/
│   ├── investimentos/
│   ├── planejamento/
│   └── relatorios/
│
├── config/
├── docs/
├── requirements/
└── manage.py
````

---

# Responsabilidades dos Apps

## autenticacao

Responsável por:

* cadastro;
* login;
* JWT;
* recuperação de senha;
* permissões.

---

## financeiro

Responsável por:

* despesas;
* rendas;
* categorias;
* cálculos financeiros;
* saldo mensal.

---

## cartoes

Responsável por:

* cartões de crédito;
* faturas;
* despesas no cartão;
* limites.

---

## parcelamentos

Responsável por:

* geração automática de parcelas;
* controle de parcelamentos;
* projeções futuras.

---

## objetivos

Responsável por:

* metas financeiras;
* aportes;
* progresso;
* distribuição de valores.

---

## reservas

Responsável por:

* reserva de emergência;
* cálculos de sobrevivência;
* regras automáticas.

---

## investimentos

Responsável por:

* patrimônio investido;
* aportes;
* valorização.

---

## planejamento

Responsável por:

* planejamentos financeiros;
* projeções futuras;
* cálculo de metas.

---

# Modelos

---

# Relacionamentos