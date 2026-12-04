# Fluxos Financeiros

Passos de domínio (criar, pagar, aportar). Telas e contrato HTTP por jornada: `docs/jornadas.md`. Regras: `docs/regras_negocio.md`.

## Criar Despesa
Usuário cria despesa → validação → salva → recalcula saldo
À vista já nasce paga.

## Parcelamento
Criação → geração de parcelas (centavos na última) → cada parcela na fatura do mês → atualização de saldo

## Pagamento
Marcar pago (ou tirar a marca) → atualização de status → recalcular saldo
Parcela: paga a primeira em aberto.
Fatura: marcar paga → parcelas e compras daquela fatura ficam pagas.

## Despesa compartilhada
Quem pagou lança e escolhe amigos + divisão → backend calcula as partes → pedido para cada amigo (aguardando)
Amigo reconhece → parte entra nas despesas dele (a pagar ao amigo) → para quem lançou, só a própria parte conta e o resto vira "te deve"
Amigo não reconhece → volta inteira para quem lançou → aviso
Editar valor, data ou divisão → todos voltam para aguardando
Acerto → abate o "te deve" (mais antiga primeiro) → do lado do amigo, a parte fica paga → não mexe em renda nem despesa

## Amizade
Convite por e-mail → amigo aceita → podem dividir
Remover → aguardando é cancelado; reconhecido continua

## Importar extrato
Escolher conta ou cartão + período → enviar arquivo → backend lê e descarta o arquivo → classifica cada linha (despesa, renda, conciliação, pagamento de fatura, aporte, estorno) → revisão com tudo marcado → usuário corrige (inclusive compartilhar) → confirmar → cria lançamentos, concilia os existentes, envia compartilhadas para reconhecer → recalcula saldos dos meses

## Aporte em objetivo
Validar saldo do mês → registrar aporte → atualizar guardado → recalcular média mensal

## Guardar todo mês
No dia combinado → pedido de confirmação por objetivo → confirmar / outro valor / não enviei → só o confirmado vira aporte

## Investimento (Fase 4)
Cadastrar ativo → (opcional) aporte tirando do saldo do mês → demonstrativo agrega a carteira
Atualizar valor atual → não mexe no caixa
Resgatar → credita o caixa; atualiza posição
