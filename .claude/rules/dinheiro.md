---
paths: "**/*.py"
---

# Dinheiro e cálculos

- Tipo: `Decimal`. Proibido `float` em valor, limite, saldo, aporte.
- Model: `DecimalField(max_digits=14, decimal_places=2)` salvo indicação em contrário.
- Arredondamento: 2 casas, `decimal.ROUND_HALF_UP`.
- Saldo atual / previsto / comprometido / livre: só serviços em `apps/financeiro`, fórmulas em `docs/calculos_financeiro.md`.
- Reserva não é despesa. Guardar dinheiro reduz saldo disponível.
- Antes de mudar fórmula: skill `guarda-calculo-financeiro` + OK do usuário.

```python
# ERRADO
valor = 10.5
saldo = rendas - despesas  # na view

# CERTO
from decimal import Decimal

valor = Decimal("10.50")
# saldo via serviço de domínio
```
