# Cálculos Financeiros

## Saldo Atual
Rendas - despesas pagas - valores guardados

## Saldo Previsto
Rendas totais - despesas futuras

## Comprometido
Parcelas futuras + despesas não pagas

## Carteira de investimentos (Fase 4)

Não entra no saldo de caixa. Serviços em `apps/investimentos`.

- Resultado do ativo = valor atual − valor aplicado
- Rentabilidade do ativo = resultado / valor aplicado (0 se aplicado = 0)
- Patrimônio investido = soma dos valores atuais dos ativos com status `ativo`
- Rentabilidade da carteira = (total atual − total aplicado) / total aplicado (0 se aplicado = 0)
- Distribuição % = valor atual do recorte / patrimônio investido

Patrimônio total (se a tela pedir, mesmo serviço ou `financeiro` orquestrando): saldo atual + valores guardados em reserva + patrimônio investido.