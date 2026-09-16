# Fluxos Financeiros

Passos de domínio (criar, pagar, aportar). Telas e contrato HTTP por jornada: `docs/jornadas.md`.

## Criar Despesa
Usuário cria despesa → validação → salva → recalcula saldo

## Parcelamento
Criação → geração de parcelas → atualização de saldo

## Pagamento
Marcar pago → atualização de status → recalcular saldo

## Aporte
Validar saldo → registrar aporte → atualizar objetivo

## Investimento (Fase 4)
Cadastrar ativo → (opcional) aporte com débito no caixa → demonstrativo agrega a carteira
Atualizar valor atual → não mexe no caixa
Resgatar → credita o caixa; atualiza posição