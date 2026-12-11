# Modelagem de Dados

## Convenções

- Nomes de entidade e campo em **pt-BR** no código (`Despesa`, `usuario`, `data_vencimento`)
- UUID em todas as entidades
- Sem hard delete. Exclusão lógica: `excluido`, `excluido_em`, `excluido_por`. Detalhe em `docs/auditoria.md`
- Trilha na entidade (`ModeloPadrao`): `criado_em` / `criado_por` na criação; `atualizado_em` / `atualizado_por` só na edição
- Decimal para valores monetários
- UTC no banco; `LANGUAGE_CODE = pt-br`

---

## Entidades Principais

### Usuário

- id (UUID)
- nome
- email
- senha (hash; nunca na API)
- versao_sessao (inteiro; sobe ao redefinir senha ou excluir conta e invalida todos os JWT emitidos antes; nunca na API)
- criado_em, criado_por (na criação)
- atualizado_em, atualizado_por (só na edição)
- excluido, excluido_em, excluido_por

---

### Sessão encerrada

Entidade `SessaoEncerrada` (app `autenticacao`). Gravada pelo "Sair": o access daquele dispositivo é recusado na hora.

- usuario
- sessao (UUID da claim `sessao` do JWT; único)

---

### Categoria

App `financeiro`. Não pode ser excluída enquanto tiver despesas. Cada usuário novo recebe as categorias padrão (`apps/financeiro/helpers/categorias_padrao.py`, via sinal no cadastro; a migração `0003` cria para quem já tinha conta).

- usuario
- nome (até 80; único por usuário entre as não excluídas, sem diferenciar maiúsculas)

---

### Despesa

App `financeiro`. Campos marcados *(fase)* ainda não existem no banco.

- usuario
- categoria
- descricao (até 120)
- observacao (opcional, até 500)
- valor (total; no parcelado, o total da compra)
- forma_pagamento (`a_vista`, `conta_a_pagar`, `cartao`, `parcelado`, `vale`)
- repeticao (`variavel`, `fixa`)
- data (pagamento ou vencimento, conforme a forma; na fixa, a primeira ocorrência)
- encerrada_em (só na fixa: primeiro dia do último mês em que vale; nulo = continua)
- cartao (obrigatório em `cartao` e `parcelado`; nulo nas outras)
- numero_parcelas (só no parcelado, 2 a 48)
- compartilhada, divisao *(Fase 5)*
- importacao *(Fase 5; de qual importação veio)*

Situação (`paga`, `a_pagar`, `atrasada`) é calculada por mês, não gravada: à vista é sempre paga; conta a pagar é paga se houver `PagamentoDespesa` daquele mês; senão, atrasada se a data do mês já passou.

### Pagamento de despesa

Marca de paga de uma conta a pagar **num mês** (a fixa é paga mês a mês). Um por despesa e mês entre os não excluídos. Tirar a marca de paga = exclusão lógica do registro.

- despesa
- mes_referencia (primeiro dia do mês)

---

### Parcela

App `parcelamentos`. Gerada pelo backend ao criar o parcelado; editar valor ou número regera só as não pagas (as antigas em aberto viram excluídas logicamente).

- despesa (o parcelamento)
- numero (1..n; único por despesa entre as não excluídas)
- valor (total ÷ n truncado; centavos de diferença na última)
- paga (bool) e paga_em

Mês da fatura e vencimento **não** são gravados: mês da fatura da compra + (numero − 1), calculados com o cartão de hoje. Paga = `paga` ou a fatura daquele mês paga.

---

### Renda

App `financeiro`.

- usuario
- descricao (até 120)
- valor
- tipo (`fixa`, `extra`)
- no_vale (vale alimentação/refeição; padrão falso)
- mes_referencia (mês e ano, guardado como o primeiro dia; de 2000 a 2100)
- encerrada_em (só na fixa: primeiro dia do último mês em que vale; nulo = continua)

---

### Cartão de Crédito

App `cartoes`.

- usuario
- nome
- final (4 dígitos, opcional; nunca o número completo, validade ou código)
- limite
- dia_fechamento
- dia_vencimento

### Fatura (calculada) e Pagamento de fatura

A fatura não é gravada: período, fechamento, vencimento, total, "sua parte" e situação são calculados por cartão e mês (mês do vencimento). Só a marca de paga é gravada, em `PagamentoFatura` (app `cartoes`), uma por cartão e mês entre as não excluídas; tirar a marca = exclusão lógica.

- cartao
- mes_referencia (primeiro dia do mês do vencimento)

---

### Conta bancária

App `contas`. `ContaBancaria`; exclusão lógica (os lançamentos importados continuam).

- usuario
- banco (lista fechada em `apps/contas/helpers/bancos.py`, com os formatos lidos)
- tipo (`corrente`, `digital`, `poupanca`)
- apelido

### Importação de extrato

App `importacoes`. `Importacao`. O arquivo não é guardado: só as linhas lidas, enquanto a importação está em revisão.

- usuario
- tipo (`conta`, `fatura`, `planilha`)
- conta ou cartao (um dos dois; nenhum na planilha)
- periodo_inicio, periodo_fim
- formato (`ofx`, `csv`, `xlsx`)
- situacao (`revisao`, `confirmada`)
- linhas (JSON: data, descrição, valor, o que vira, situação, marcada, categoria, categoria nova da planilha, ativo, compartilhamento)
- quantidade (lançamentos criados ou conciliados)
- confirmada_em

---

### Modelo de planilha

App `importacoes`. `ModeloPlanilha`. Jeito de ler a planilha de uma pessoa, salvo na importação.

- usuario
- nome (até 60; salvar com o mesmo nome atualiza)
- mapeamento (JSON: abas ignoradas, ano, blocos com linha do cabeçalho, colunas, tipo, data, onde parar e o texto do cabeçalho de cada coluna usada, para reconhecer arquivos iguais)

---

### Amizade

App `amigos`. Um convite por par enquanto pendente ou aceito.

- solicitante (usuario)
- convidado (usuario; nulo enquanto o e-mail não tem conta, e o convite aparece para quem entrar com esse e-mail)
- email_convidado
- situacao (`pendente`, `aceita`, `recusada`, `cancelada`, `removida`)
- respondido_em

### Compartilhamento

Um por despesa compartilhada (`Compartilhamento`, 1:1 com a despesa). A parte de quem lançou é o restante.

- despesa
- divisao (`igual`, `renda`, `valor`, `amigo`)

### Participação em despesa compartilhada

`Participacao`, uma por amigo da despesa.

- compartilhamento
- amizade
- participante (usuario amigo)
- valor_parte (sobre o valor da despesa; no mês, na proporção do valor do mês)
- percentual (só na divisão por renda; o amigo vê só isto, nunca a renda)
- situacao (`aguardando`, `reconhecida`, `nao_reconhecida`, `cancelada`)
- categoria_participante (escolhida ao reconhecer)
- respondido_em
- lembrete_enviado_em
- valor_acertado

### Acerto

- amizade
- credor (usuario que recebeu)
- devedor (usuario amigo)
- valor
- data

Ao registrar, distribui `valor_acertado` nas participações reconhecidas do devedor, da mais antiga para a mais nova.

---

### Objetivo

Planejamento, cofrinho e reserva de emergência são a mesma entidade. App `objetivos`.

- usuario
- nome
- tipo (`objetivo`, `reserva_emergencia`; no máximo uma reserva por usuário)
- valor_alvo (nulo na reserva: calculado pelos gastos fixos atuais)
- data_alvo (mês e ano; opcional na reserva)
- modelo_reserva (`3`, `6`, `12`, `personalizado`; só na reserva)
- meses_reserva, valor_fixo_reserva (só no `personalizado`)
- descricao (opcional)
- status gravado (`ativo`, `pausado`)

Valor guardado, média mensal, progresso, previsão e `concluido` (guardado ≥ alvo) são calculados. Constraint `uma_reserva_por_usuario` entre os não excluídos.

### Movimentação de objetivo

- objetivo
- tipo (`aporte`, `resgate`)
- valor
- data
- origem (`manual`, `guardar_todo_mes`, `exclusao`, `saldo_inicial`)
- tira_do_saldo (padrão verdadeiro; falso no dinheiro que já estava guardado antes do app)

Guardado = aportes − resgates (`MovimentacaoObjetivo`).
### Plano de guardar todo mês

`PlanoGuardar` (um por usuário) e `ItemPlanoGuardar` (um por plano e objetivo).

- usuario
- dia_lembrete (1..28, padrão 5)
- itens: objetivo + valor_planejado

### Confirmação de guardar todo mês

`ConfirmacaoGuardar`, uma por objetivo e mês. `pendente` não é gravado: é a falta de confirmação.

- objetivo
- mes_referencia
- situacao (`confirmado`, `outro_valor`, `nao_enviado`)
- valor_planejado (cópia do plano no momento)
- valor_enviado
- movimentacao (o aporte gerado; corrigir troca o aporte)

---

### Investimento (ativo da carteira)

App `investimentos`. Entidade `Investimento`, campo `usuario`. `valor_aplicado` e `valor_atual` são a posição de hoje e só mudam pelas movimentações (serviços em `services/operacoes.py`).

- nome
- tipo (`renda_fixa`, `acao`, `fii`, `tesouro`, `cripto`, `fundo`, `outro`)
- instituicao
- valor_aplicado
- valor_atual
- quantidade (opcional)
- data_aplicacao_inicial (opcional)
- observacao (opcional)
- status (`ativo`, `encerrado`)

Resultado, rentabilidade, distribuição e patrimônio investido são calculados (`services/carteira.py`).

### Movimentação de investimento

- investimento
- tipo (`aporte`, `resgate`, `atualizacao_valor`)
- valor
- data
- tira_do_saldo (bool; só no aporte)

`MovimentacaoInvestimento`. Nunca é apagada, nem ao encerrar. O cadastro grava o aporte inicial; resgate baixa o aplicado na mesma proporção do atual.

---

### Preferência de aparência

Entidade `PreferenciaAparencia` (app `autenticacao`), no máximo uma por usuário (`usuario` 1:1). Regras: `docs/regras_negocio.md` §14.2 a §14.4.

- usuario
- modo (`claro`, `escuro`, `sistema`)
- paleta (`azul`, `ardosia`, `verde`, `roxo`, `laranja`, `grafite`, `personalizada`)
- cor_primaria (`#RRGGBB`; obrigatória só se `paleta = personalizada`)
- cores_graficos (lista de 7 `#RRGGBB`; opcional, só na `personalizada`)

---

### Preferência do painel

Entidade `PreferenciaPainel` (app `autenticacao`), no máximo uma por usuário. O primeiro `PATCH` completa com o padrão o que não veio. Regras: `docs/regras_negocio.md` §14.5 e §14.6. JSON validado pelo backend contra a lista fechada de quadros, tipos, modelos e tamanhos.

- usuario
- quadros (lista ordenada: `id`, `visivel`, `tamanho` `2|3|4|6`, `tipo`, `modelo`, `mostrar_valores`)
- resumo (lista ordenada: `id`, `visivel`, `destaque`, `largo`; no máximo um destaque)
- grafico_carteira (`tipo`, `agrupar` `tipo|ativo|instituicao`, `cores` `tema|vibrante|suave|personalizadas`, `cores_personalizadas`, `mostrar_valores`, `mostrar_percentuais`)

---

### Acesso rápido (credencial WebAuthn / passkey)

Entidade `CredencialAcessoRapido`, várias por usuário (uma por dispositivo). Regras: `docs/regras_negocio.md` §2.4. Exclusão lógica e trilha como as demais (`ModeloPadrao`).

- usuario
- credencial_id (identificador da passkey, único)
- chave_publica
- contador_assinaturas (detecta credencial clonada)
- nome_dispositivo (ex.: "iPhone da Iasmin"; editável)
- ultimo_uso_em

O desafio (challenge) de cada cerimônia é temporário: uso único, expira em 5 minutos. Onde guardar (cache do Django ou tabela) fica no PLAN, porque não há Redis na fase grátis (`docs/hospedagem.md`).
