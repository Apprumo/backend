---
name: guarda-calculo-financeiro
description: Portão antes de alterar fórmulas de saldo, reserva, parcela ou aporte. Use when changing financial calculations or docs/calculos_financeiro.md.
---

# Portão de cálculo

**Pare. Não edite ainda.**

1. Cite a fórmula atual em `docs/calculos_financeiro.md` (saldo atual / previsto / comprometido / livre).
2. Mostre a fórmula proposta em `Decimal` (não float) e onde o serviço em `apps/financeiro` mudaria.
3. Confirme: reserva continua não sendo despesa; valores guardados reduzem saldo disponível.
4. Liste testes de cálculo que precisam mudar.
5. Peça OK. Sem OK, não altere serviço nem o doc da fórmula.
