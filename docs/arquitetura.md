# Arquitetura do Backend

## Objetivo

O backend do Apprumo será responsável por centralizar toda a lógica financeira do sistema.

Toda regra de negócio deve existir exclusivamente no backend.

Idioma do código e da API: **pt-BR** (`AGENTS.md`). Banco: **PostgreSQL**. Deploy: `docs/hospedagem.md` (Angular na Vercel; esta API **não**). Contrato do front: `docs/frontend.md`.

---

# Estrutura do Projeto

```text
backend/
│
├── apps/
│   ├── comum/                 # ModeloPadrao (abstrato)
│   ├── autenticacao/          # views/, serializers/, models/, tests/, enums/, helpers/, urls.py
│   ├── financeiro/
│   ├── cartoes/
│   ├── parcelamentos/
│   ├── objetivos/
│   ├── reservas/
│   ├── investimentos/
│   ├── amigos/
│   ├── emprestimos/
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

Layout da API e models: `docs/padrao_crud.md`.

## comum

Infraestrutura: `ModeloPadrao`, managers de exclusão lógica, `ExclusaoFisicaProibida`. Sem regra financeira.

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

* cadastro de ativos da carteira;
* aportes e resgates;
* atualização de valor (marcação);
* demonstrativo (totais, rentabilidade, distribuição).

Não calcula saldo de caixa (isso é `financeiro`). Ver `docs/regras_negocio.md` §12.

## emprestimos

Responsável por:

* empréstimos concedidos a alguém e tomados de alguém;
* plano de parcelas do empréstimo e cascata de excedente;
* visão consolidada "a receber" / "a pagar".

Contraparte: uma amizade aceita (`apps.amigos`) ou um nome livre, quando a
pessoa não usa o Apprumo. Não gera despesa/renda em `apps.financeiro` — tem
saldo e cálculos próprios, separados do saldo do mês.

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

---

# Hospedagem (resumo)

- Postgres gerenciado (Neon, Supabase ou o Postgres do provedor da API), via `DATABASE_URL`.
- API + Celery + Redis em plataforma com processo longo (Railway, Render, Fly.io, Cloud Run).
- Frontend Angular na Vercel. Não publicar este Django como serverless na Vercel.
