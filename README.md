# Apprumo-backend

Sistema de controle financeiro pessoal desenvolvido com Python, Django e PostgreSQL.

O objetivo do projeto é centralizar o gerenciamento financeiro do usuário em uma única plataforma, permitindo controle de:

- despesas, 
- rendas,
- cartões de crédito,
- parcelamentos,
- objetivos financeiros,
- reservas de emergência,
- investimentos,
- e planejamento financeiro.

---

# Tecnologias

## Backend

- Python 3.12+ (alvo 3.13)
- Django 6.1
- Django REST Framework
- PostgreSQL

## Bibliotecas Principais

Versões pinadas em `requirements/` (conferidas em 2026-09-15):

- drf-spectacular
- django-filter
- Simple JWT
- Celery + Redis
- django-cors-headers (frontend na Vercel)
- gunicorn / WhiteNoise

Setup: `make requirements`, `make env`, `make banco` (Postgres local). Detalhe: `docs/desenvolvimento.md` e `requirements/README.md`.
Hospedagem (API ≠ Vercel; Postgres gerenciado): `docs/hospedagem.md`.
Frontend (outro repo): Angular 22 na Vercel — `docs/frontend.md`.

Idioma do projeto: **português brasileiro** (código, API, testes, docs).

## Trabalho assistido por IA

Fluxos, regras e portões: `docs/ai.md` (constituição em `AGENTS.md`).
Hábito: `/nova-feature`, `/melhoria`, `/analisa-bug`, `/corrigir-bug`, `/revisar`.

---

# Objetivos do Projeto

O sistema busca oferecer:

- Controle financeiro completo
- Organização de gastos e receitas
- Planejamento financeiro
- Controle de cartões e faturas
- Gestão de reservas financeiras
- Acompanhamento de investimentos
- Projeções financeiras mensais
- Segurança e isolamento de dados por usuário

---

# Funcionalidades

## Usuários

- Cadastro e autenticação
- JWT Authentication
- Isolamento completo de dados

---

## Despesas

- Despesas fixas
- Despesas variáveis
- Status de pagamento
- Categorias personalizadas
- Controle mensal

---

## Parcelamentos

- Criação de despesas parceladas
- Geração automática de parcelas
- Controle individual de pagamento
- Projeção de parcelas futuras

---

## Cartões de Crédito

- Cadastro de múltiplos cartões
- Controle de limite
- Controle de faturas
- Associação de despesas ao cartão
- Parcelamentos no cartão

---

## Rendas

- Rendas fixas
- Rendas extras
- Aplicação automática em meses futuros

---

## Objetivos Financeiros

- Criação de metas financeiras
- Controle de progresso
- Aportes manuais
- Distribuição automática de dinheiro

---

## Reserva de Emergência

O sistema permitirá:

- Reserva simplificada
- Reserva baseada em custo de vida
- Reserva híbrida

### Fórmula Base

```math
Reserva = DespesasFixasMensais \times MesesDeSegurança
```

---

## Planejamento Financeiro

Criação de planos financeiros como:

> "Quero juntar R$ 20.000 em 12 meses"

### Fórmula

```math
AporteMensal = \frac{ValorObjetivo - ValorInicial}{QuantidadeDeMeses}
```

---

## Investimentos

O app funciona como **demonstrativo da carteira**: o usuário cadastra cada ativo (ações, Tesouro, FIIs, fundos, etc.) e o backend mostra totais, rentabilidade e distribuição.

Controle da Fase 4:

- cadastro de ativos,
- valor aplicado e valor atual,
- aportes e resgates (afetam o caixa),
- demonstrativo agregado.

Expansões depois da Fase 4:

- dividendos,
- preço médio automático,
- integração com corretoras,
- gráficos avançados.

Regras: `docs/regras_negocio.md` §12. Fora do MVP.

---

# Arquitetura do Projeto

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
├── requirements/
├── docs/
└── manage.py
```

Linguagem: pt-BR. Banco: PostgreSQL. Deploy da API: não usar Vercel — ver `docs/hospedagem.md`.

---

# Estrutura Conceitual

O sistema será baseado em:

- movimentações financeiras,
- serviços financeiros centralizados,
- projeções financeiras automáticas.

---

# Tipos de Saldo

| Tipo | Descrição |
|---|---|
| Saldo Atual | Dinheiro disponível |
| Saldo Previsto | Projeção futura |
| Saldo Comprometido | Parcelas futuras |
| Saldo Livre | Valor disponível para gastar |

---

# Regras de Negócio

## Isolamento

Cada usuário possui dados totalmente isolados.

---

## Despesas

- Toda despesa deve possuir categoria
- Toda despesa pertence a um usuário
- Despesas não pagas afetam obrigações futuras

---

## Parcelamentos

- Cada parcela pertence a um mês específico
- Parcelas possuem pagamento independente

---

## Reservas

- Valores guardados não são despesas
- Guardar dinheiro reduz saldo disponível
- O sistema mantém histórico completo de aportes

---

# MVP Inicial

A primeira versão do sistema conterá:

- autenticação,
- despesas,
- rendas,
- categorias,
- parcelamentos,
- cartões,
- objetivos financeiros,
- reserva de emergência,
- cálculo financeiro mensal.

---

# Funcionalidades Futuras

- Importação de faturas PDF
- OCR
- Open Finance
- Integração bancária
- Notificações
- Dashboards avançados
- IA para análise financeira

---

# Princípios do Projeto

O backend deve garantir:

- previsibilidade financeira,
- integridade dos dados,
- centralização das regras de negócio,
- cálculos consistentes,
- separação de responsabilidades.

Toda lógica financeira deverá existir exclusivamente no backend.

Código, API, testes e mensagens em **pt-BR**. Instantes no banco em UTC.

---

# Autor

Iasmin Borba

Projeto desenvolvido para estudos, organização financeira pessoal e evolução contínua da arquitetura financeira do sistema.
