# Cálculos Financeiros

Todos no backend. O front só exibe. Arredondamento: 2 casas, `ROUND_HALF_UP`. Regras: `docs/regras_negocio.md`.

## Despesa que conta para o usuário

Valor que entra nos totais do mês, por despesa:

- despesa só dele: o valor da despesa (ou da parcela do mês);
- compartilhada, quem lançou, amigo **aguardando reconhecer** ou que **não reconheceu**: conta a parte desse amigo para quem lançou (ou seja, enquanto ninguém reconhece, conta inteira);
- compartilhada, quem lançou, amigo **reconheceu**: a parte desse amigo **não** conta;
- compartilhada, o amigo que reconheceu: só a parte dele;
- compra do amigo no cartão, reconhecida: zero para quem lançou (a compra fica na fatura, não nas despesas).

## Totais do mês

- Total de despesas = soma da "despesa que conta" do mês
- Despesas pagas = parte paga desse total (à vista conta como paga)
- Despesas a pagar = total de despesas − despesas pagas
- Guardado no mês = aportes confirmados nos objetivos − resgates do mês
- Investido no mês = aportes em investimento marcados para tirar do saldo − resgates da carteira, com data no mês (ativo excluído não conta; pode ser negativo)

Serviço: `apps/financeiro/services/resumo_mes.py` (`GET /resumo-mes/`). Rendas do mês = extras do mês + fixas que começaram até o mês e não foram encerradas antes dele. Despesas do mês = variáveis com data no mês + fixas que começaram até o mês e não foram encerradas antes dele.

## Saldo Atual
Rendas do mês − despesas pagas − guardado no mês − investido no mês

(Não há marca de "renda recebida": a renda do mês conta inteira.)

## Vale alimentação/refeição

Renda com `no_vale` e despesa com forma `vale` ficam fora de total de rendas, total de despesas, pagas, a pagar, saldo atual, saldo previsto e comprometido. Elas formam um saldo separado:

- Vale do mês: rendas = soma das rendas no vale; despesas = soma das despesas no vale; saldo = rendas − despesas
- A despesa no vale nasce paga (como a à vista)
- Gastos por categoria contam tudo (conta + vale); a base do percentual é total de despesas + despesas no vale
- Gastos fixos atuais (reserva de emergência) contam as fixas no vale

## Saldo Previsto
Rendas do mês − total de despesas − guardado no mês − investido no mês

## Comprometido
Parcelas futuras + despesas não pagas

= despesas não pagas do mês + parcelas de faturas posteriores ao mês, não pagas. Guardado e investido no mês valem 0 até as Fases 3 e 4.

## Gastos por categoria
Total por categoria das despesas do mês (no parcelado, a parcela do mês); percentual = total da categoria / total de despesas × 100, com 1 casa (`ROUND_HALF_UP`); a última categoria fecha 100%. Ordem: maior total primeiro.

## Amigos

- Te deve (por amigo) = partes reconhecidas do amigo nos meses que já chegaram − acertos registrados
- Aguardando reconhecer = partes dos amigos ainda sem resposta
- Acerto não é renda nem despesa; não entra no saldo. Abate da despesa mais antiga para a mais nova; acima do devido é recusado
- Despesa compartilhada no mês (quem lançou): valor do mês − partes reconhecidas dos amigos naquele mês. Aguardando ou não reconhecida: conta inteira
- Parte do amigo no mês = parte × valor do mês / valor da despesa (parcelado e fixa), 2 casas `ROUND_HALF_UP`. Do lado do amigo entra como a pagar, nos mesmos meses; fica paga conforme os acertos
- Serviços: `apps/amigos/services/` (`divisao.py`, `compartilhamento.py`, `meses.py`, `saldos.py`)

## Divisão de despesa compartilhada

- Partes iguais: `parte = truncar(total / pessoas)`; quem lançou fica com `total − parte × (pessoas − 1)`. A simulação (`POST /despesas/simular-divisao/`) usa o mesmo serviço
- % da renda: `parte_i = total × renda_i / soma das rendas` (rendas do mês de referência); quem lançou fica com o restante para fechar o total
- Valor de cada um: quem lançou fica com `total − soma das partes dos amigos` (não pode ser negativo)
- Compra do amigo: amigo(s) com 100%, em partes iguais (centavos que sobrarem no último); só no cartão

## Parcelas

`parcela = truncar(total / n)`; a última fica com `total − parcela × (n − 1)`.

## Fatura do cartão

Serviços: `apps/cartoes/services/fatura.py` e `lancamentos.py`; parcelas em `apps/parcelamentos/services/parcelas.py`.

- Mês da fatura = mês do vencimento. Vence no mesmo mês do fechamento se `dia_vencimento > dia_fechamento`; senão, no mês seguinte. Dia maior que o mês = último dia do mês.
- Compra entra na fatura cujo fechamento é o primeiro ≥ data da compra; a parcela k entra na fatura da compra + (k − 1) meses.
- No cartão, a despesa conta no mês da fatura (não no mês da compra), com a situação da fatura: paga se a fatura está paga (ou a parcela foi paga sozinha), atrasada se passou o vencimento, senão a pagar.
- Situação da fatura: paga (marcada); aberta (hoje ≤ fechamento); atrasada (hoje > vencimento); senão fechada · a pagar.

- Total da fatura = compras e parcelas do período da fatura − estornos
- A sua parte = total da fatura − partes de amigos reconhecidas
- Comprometido do cartão = compras e parcelas não pagas, incluindo futuras (despesa fixa no cartão conta até a fatura atual)
- Limite disponível = limite − comprometido (informativo)

## Objetivos

- Valor guardado = aportes − resgates
- Média mensal = (alvo − guardado) / meses restantes (do próximo mês até o mês alvo, inclusive)
- Progresso = guardado / alvo × 100
- Reserva de emergência (modelo N meses) = gastos fixos atuais × N; personalizada = maior entre (gastos fixos × N) e o valor fixo informado
- Simulador: valor por objetivo = renda do mês × percentual; meses até terminar = teto(falta / valor); `passa_da_sobra` quando o total passa de rendas − despesas do mês
- Concluído = guardado ≥ alvo (calculado, não gravado); progresso limitado a 100
- Aporte ≤ saldo atual do mês; resgate ≤ guardado. Aporte "já estava guardado" (`tira_do_saldo=false`, origem `saldo_inicial`, ou `ja_guardado` na criação) soma no guardado, mas não confere o saldo nem entra no guardado no mês. Excluir o objetivo devolve o guardado ao saldo (resgate de origem `exclusao`)
- Guardar todo mês: confirmar (ou "outro valor") gera o aporte do mês; "não enviei" não gera nada; corrigir troca o aporte

Serviços: `apps/objetivos/services/` (`calculos.py`, `movimentos.py`, `aportes.py`, `simulador.py`, `guardar_todo_mes.py`). O guardado no mês do resumo vem de `movimentos.guardado_no_mes`.

## Carteira de investimentos (Fase 4)

Não entra no saldo de caixa (só o aporte marcado para tirar do saldo do mês e o resgate). Serviços em `apps/investimentos/services/` (`carteira.py`, `operacoes.py`, `movimentos.py`). Tudo em 2 casas, `ROUND_HALF_UP`.

- Resultado do ativo = valor atual − valor aplicado
- Rentabilidade do ativo = resultado / valor aplicado × 100 (0 se aplicado = 0)
- Resgate: novo aplicado = aplicado × (atual − resgate) / atual; atualização de valor só muda o atual
- Aporte que tira do saldo ≤ saldo atual do mês da `data`
- Patrimônio investido = soma dos valores atuais dos ativos com status `ativo`
- Rentabilidade da carteira = (total atual − total aplicado) / total aplicado × 100 (0 se aplicado = 0)
- Distribuição % = valor atual do recorte (tipo, ativo ou instituição) / patrimônio investido; soma ajustada no último item para fechar 100%

Patrimônio total (se a tela pedir, mesmo serviço ou `financeiro` orquestrando): saldo atual + valores guardados nos objetivos + patrimônio investido.

## Painel inicial (J21)

`GET /painel/` só junta números dos serviços donos (`apps/painel/services/painel.py`): resumo do mês, gastos por categoria, próximas a pagar, 6 meses (rendas, despesas e sobra = rendas − despesas de cada mês, terminando no mês pedido), objetivos, carteira e faturas do mês por cartão. Faturas do mês (quadrinho) = soma dos totais dessas faturas. Amigos = quanto os amigos te devem, de `apps/amigos/services/saldos.py`.

## Importação de extrato (J29)

Leitura (`apps/importacoes/services/leitura.py`): OFX, CSV e .xlsx (todas as abas; zip + XML, sem biblioteca extra), até 10 MB; PDF recusado até haver banco testado. Classificação (`classificacao.py`) segue §13.3: duplicada (mesma data, valor e descrição) e fora do período não vêm marcadas; conta a pagar do mês com o mesmo valor concilia; entrada com o valor de uma renda do mês concilia; "fatura" com o total de uma fatura do mês paga a fatura; "aplicação" vira aporte no ativo; na fatura, "NN/MM" com parcela de mesmo número e valor concilia, estorno entra com valor negativo no cartão e pagamento marca a fatura anterior como paga. Planilha: entrada/saída pela coluna `tipo`, pelo sinal do valor ou, sem negativos, tudo é saída; "vale" (forma, tipo, categoria ou descrição) vira `despesa_vale`/`renda_vale`; a categoria é casada pelo nome, sem diferenciar maiúsculas, ou criada ao confirmar. Totais da revisão: despesas = sua parte das linhas que viram despesa − estornos; a receber = partes dos amigos; entradas = rendas.
