# API REST

Idioma: **pt-BR** (rotas, campos JSON, mensagens de erro). Prefixo `/api/v1/`.

Views e serializers novos seguem `docs/padrao_crud.md` (arquivo por recurso, ViewSet sem `queryset`, `fields` explícito).

`DELETE` HTTP, quando existir, é **exclusão lógica** (`docs/auditoria.md`). O registro permanece no banco.

Toda resposta JSON inclui `mensagem` (texto para o cliente). Sucesso **não** usa 204 — 200/201 com corpo. Erro de validação: `mensagem` + `erros` (por campo). Demais erros: só `mensagem`.

## Base URL

`/api/v1/`

---

## Endpoints

### Autenticação

- `POST /auth/cadastro/` — body: `nome`, `email`, `senha` → 201 com `mensagem`, `id`, `nome`, `email`, `criado_em`, `access`, `refresh`
- `POST /auth/login/` — body: `email`, `senha` → 200 com `mensagem`, `access`, `refresh`; 429 acima de 30 tentativas/h por IP ou 10/h por e-mail
- `POST /auth/refresh/` — body: `refresh` → 200 com `mensagem`, `access` e `refresh` (rotação; o anterior vai à blacklist)
- `POST /auth/sair/` — body: `refresh` → 200 com `mensagem`; encerra a sessão deste dispositivo (refresh e access recusados na hora), sem afetar os outros
- `GET /auth/usuario/` — Bearer → 200 com `mensagem`, `id`, `nome`, `email`, `foto` (URL absoluta ou `null`), `criado_em`
- `PATCH /auth/usuario/` (J30) — Bearer, multipart; tudo opcional (parcial): `nome`, `email` (400 se já usado por outra conta), `foto` (arquivo de imagem), `remover_foto` (bool; ignorado se `foto` vier junto) → 200 com os mesmos campos do `GET`
- `POST /auth/usuario/excluir/` — Bearer → 200 com `mensagem` (exclusão lógica)
- `POST /auth/recuperacao/` — body: `email` → 200 com `mensagem` e link `{FRONTEND_URL}/recuperar/nova#token=...`; 404 se não houver conta; 429 se passar do limite
- `POST /auth/recuperacao/confirmar/` — body: `token`, `nova_senha` → 200 com `mensagem`, 400 ou 429

`usuario` / `usuario_id` nunca são aceitos no body. Senha não retorna no JSON.

Sessão (`docs/regras_negocio.md` §2.3): `access` 5 min, `refresh` 30 min com rotação. Redefinir a senha ou excluir a conta encerra **todas** as sessões na hora: qualquer `access` ou `refresh` anterior recebe 401 `{"mensagem": "Sessão encerrada. Entre novamente."}`. Após o reset, o dono recebe e-mail avisando da troca.

### Preferências da conta (J21, J22)

Uma por usuário; valem em qualquer aparelho. Sem preferência salva, o `GET` devolve o padrão (não é 404). O primeiro `PATCH` cria.

- `GET`/`PATCH /auth/usuario/aparencia/` — `modo` (`claro`, `escuro`, `sistema`), `paleta` (`azul`, `ardosia`, `verde`, `roxo`, `laranja`, `grafite`, `personalizada`), `cor_primaria` (`#RRGGBB` ou `null`), `cores_graficos` (7 × `#RRGGBB` ou `[]`), `atualizado_em` (só leitura). Padrão: `sistema` + `azul`.
  - 400 `paleta` fora da lista; 400 `cor_primaria` ausente na `personalizada` ou com contraste menor que 4,5:1 com o branco (a mensagem diz o contraste); 400 `cores_graficos` com quantidade diferente de 7 ou cor fora do formato.
  - Paleta pronta limpa `cor_primaria` e `cores_graficos`.
- `GET`/`PATCH /auth/usuario/painel/` — `quadros`, `resumo`, `grafico_carteira`, `atualizado_em`. Lista fechada em `apps/autenticacao/helpers/painel.py` (§14.5, §14.6):
  - `quadros[]`: `id` (`resumo`, `categorias`, `seis_meses`, `proximas`, `objetivos`, `carteira`, `faturas`, `amigos`), `visivel`, `tamanho` (2, 3, 4 ou 6 colunas de 6), `tipo`, `modelo`, `mostrar_valores`
  - `resumo[]`: `id` (`rendas`, `despesas`, `pagas`, `a_pagar`, `guardado`, `saldo_previsto`, `amigos`, `faturas`, `investido`), `visivel`, `destaque` (no máximo um), `largo`
  - `grafico_carteira`: `tipo` (`pizza`, `rosca`, `meia_lua`, `barras`, `tabela`), `agrupar` (`tipo`, `ativo`, `instituicao`), `cores` (`tema`, `vibrante`, `suave`, `personalizadas`), `cores_personalizadas` (até 12), `mostrar_valores`, `mostrar_percentuais`
  - 400 para quadro, tipo, modelo ou tamanho fora da lista, ids repetidos ou dois destaques. Preferência salva que deixou de ser válida volta como o padrão no `GET`.

### Categorias (J6)

- `GET /categorias/` → `mensagem`, `categorias[]` (`id`, `nome`, `criado_em`), em ordem de nome
- `POST /categorias/` — body: `nome` → 201
- `GET /categorias/{id}/`, `PATCH /categorias/{id}/` — body: `nome`
- `DELETE /categorias/{id}/` → 200 com `mensagem` (exclusão lógica); 400 se a categoria tiver despesas

Nome único por usuário, sem diferenciar maiúsculas (400 em `erros.nome`). Categoria de outro usuário → 404.

Toda conta nova já nasce com categorias padrão (Moradia, Contas da casa, Mercado, Restaurantes e delivery, Transporte, Saúde, Educação, Lazer, Assinaturas, Compras, Cuidados pessoais, Outros). Elas são categorias comuns do usuário: dá para renomear ou excluir.

### Despesas (J7, J8)

Formas do MVP: `a_vista` e `conta_a_pagar` (`cartao` e `parcelado` chegam com a Fase 2 e hoje dão 400). Repetição: `variavel` ou `fixa`.

`vale` = paga com vale alimentação/refeição: nasce paga (como a à vista) e sai do saldo do vale, não do saldo da conta. Pode ser fixa; a reserva de emergência conta a fixa no vale nos gastos fixos.

- `GET /despesas/?mes=AAAA-MM` (sem `mes`, o atual) → `mensagem`, `mes`, `despesas[]`:
  `id`, `descricao`, `observacao`, `valor`, `categoria` (`id`, `nome`), `forma_pagamento`, `repeticao`, `data` (a original), `data_no_mes` (a data dela neste mês), `situacao` (`paga`, `a_pagar`, `atrasada`, calculada), `encerrada_em` (`AAAA-MM` ou `null`)
- `POST /despesas/` — body: `descricao`, `observacao` (opcional, até 500), `valor`, `categoria` (id), `forma_pagamento`, `repeticao`, `data` → 201 com a despesa (`categoria` como id)
- `GET /despesas/{id}/`, `PATCH /despesas/{id}/` (mesmos campos, parcial)
- `DELETE /despesas/{id}/` → 200 com `mensagem` (exclusão lógica; a fixa sai de todos os meses)
- `POST /despesas/{id}/pagar/` — body opcional: `mes` (`AAAA-MM`; padrão: o mês da data na variável, o atual na fixa) → 200 com a despesa daquele mês. 400 na à vista ou no vale, ou em mês em que ela não vale
- `POST /despesas/{id}/desfazer-pagamento/` — body opcional: `mes` → 200; 400 na à vista ou no vale
- `POST /despesas/{id}/encerrar/` — body opcional: `mes` (último mês em que vale; padrão o atual) → 200; 400 se não for fixa ou se o mês for antes do primeiro

A fixa vale do mês da `data` em diante, no mesmo dia (ou no último dia de meses mais curtos), até `encerrada_em`. Cada mês da fixa é pago separadamente. Categoria de outro usuário → 400 em `erros.categoria`; despesa de outro usuário → 404.

### Rendas (J9)

- `GET /rendas/?mes=AAAA-MM` → `mensagem`, `mes`, `rendas[]`: `id`, `descricao`, `valor`, `tipo` (`fixa`, `extra`), `no_vale` (vale alimentação/refeição; padrão `false`), `mes_referencia` (`AAAA-MM`), `encerrada_em` (`AAAA-MM` ou `null`), `criado_em`
- `POST /rendas/` — body: `descricao`, `valor`, `tipo`, `no_vale` (opcional), `mes_referencia` (`AAAA-MM`, de 2000 a 2100) → 201
- `GET /rendas/{id}/`, `PATCH /rendas/{id}/`, `DELETE /rendas/{id}/` (exclusão lógica)
- `POST /rendas/{id}/encerrar/` — body opcional: `mes` → 200; 400 se não for fixa

A extra vale só no `mes_referencia`; a fixa vale dele em diante até `encerrada_em`.

### Resumo do mês (J10)

- `GET /resumo-mes/?mes=AAAA-MM` → `mensagem`, `mes`, `total_rendas`, `total_despesas`, `despesas_pagas`, `despesas_a_pagar`, `despesas_atrasadas`, `guardado_no_mes`, `investido_no_mes`, `saldo_atual`, `saldo_previsto`, `comprometido`, `vale` (`rendas`, `despesas`, `saldo`: o vale alimentação/refeição, fora dos totais e saldos da conta), `quantidade_despesas`, `quantidade_rendas`, `gastos_por_categoria[]` (`categoria` {`id`, `nome`}, `total`, `percentual` com 1 casa, somando 100), `proximas_a_pagar[]` (até 5 não pagas: `tipo` `despesa` ou `fatura`, `id` — da despesa ou do cartão —, `descricao`, `valor`, `data_no_mes`, `situacao`; o que é do cartão vem somado numa linha por fatura)

Somente leitura. Fórmulas em `docs/calculos_financeiro.md`; o cliente não recalcula. `mes` inválido → 400.

### Cartões e fatura (J11, J25)

- `GET /cartoes/` → `mensagem`, `cartoes[]`: `id`, `nome`, `final` (4 dígitos ou `null`), `limite`, `dia_fechamento`, `dia_vencimento`, `criado_em` e, calculados, `comprometido`, `limite_disponivel`, `fatura_atual` (`mes`, `total`, `situacao`, `data_vencimento`)
- `POST /cartoes/` — body: `nome`, `final` (opcional), `limite`, `dia_fechamento`, `dia_vencimento` (1 a 31) → 201. Número completo, validade e código nunca são aceitos nem guardados.
- `GET /cartoes/{id}/`, `PATCH /cartoes/{id}/`, `DELETE /cartoes/{id}/` (exclusão lógica: compras lançadas ficam; faturas depois do mês da exclusão deixam de existir)
- `GET /cartoes/{id}/faturas/{AAAA-MM}/` → `mes`, `periodo_inicio`, `data_fechamento`, `data_vencimento`, `situacao` (`aberta`, `fechada_a_pagar`, `paga`, `atrasada`), `total`, `sua_parte`, `de_amigos` (partes reconhecidas de amigos), `lancamentos[]` (`id` da despesa, `descricao`, `observacao`, `categoria`, `data` da compra, `valor` no mês, `tipo` `compra`/`parcela`/`fixa`, `parcela` {`numero`, `total`} ou `null`)
- `POST /cartoes/{id}/faturas/{AAAA-MM}/pagar/` e `/desfazer-pagamento/` → 200 com a fatura

O mês da fatura é o do **vencimento**. Se o dia de vencimento for maior que o de fechamento, fecha e vence no mesmo mês; senão, vence no mês seguinte ao fechamento. Compra até o dia do fechamento cai na fatura dele; depois, na seguinte (`apps/cartoes/helpers/fatura.py`).

### Despesa no cartão e parcelas (J12–J14)

- `POST`/`PATCH /despesas/` aceitam `forma_pagamento` `cartao` e `parcelado`, com `cartao` (id, do próprio usuário) e, no parcelado, `numero_parcelas` (2 a 48). Parcelado não pode ser fixo. Fora do cartão, `cartao` e `numero_parcelas` viram `null`.
- No cartão, a despesa entra nas despesas do **mês da fatura**; `GET /despesas/?mes=` traz `cartao` {`id`, `nome`}, `parcela` {`numero`, `total`} ou `null`, `valor` (o do mês; no parcelado, a parcela) e `valor_total`. `data_no_mes` é o vencimento da fatura.
- `POST /despesas/{id}/pagar/` e `/desfazer-pagamento/` → 400 no cartão: paga-se a fatura (ou a parcela).
- Criar o parcelado gera as parcelas. Editar valor ou número regera só as não pagas; com parcela paga, mudar forma, cartão ou data → 400.
- `GET /despesas/{id}/parcelas/` → `despesa` (`id`, `descricao`, `valor_total`, `numero_parcelas`, `data`, `cartao`), `pagas`, `ja_pago`, `falta_pagar`, `parcelas[]` (`id`, `numero`, `valor`, `mes_fatura`, `vencimento`, `situacao` `paga`/`atrasada`/`proxima`/`futura`, `paga_em`)
- `POST /despesas/{id}/parcelas/pagar-proxima/` — paga a primeira em aberto (§5.3); 400 se todas pagas
- `POST /despesas/{id}/parcelas/desfazer-ultima/` — tira a marca da última paga por aqui
- `POST /parcelamentos/simular/` — body: `valor`, `numero_parcelas` → `valor_parcela`, `valor_ultima`, `parcelas[]` (para o formulário mostrar antes de salvar)

Parcela paga sozinha ou pela fatura do mês dela conta como paga. Despesa ou cartão de outro usuário → 404 (ou 400 em `erros.cartao` no body).

### Objetivos e reserva de emergência (J15–J17)

- `GET /objetivos/` → `gastos_fixos_atuais`, `objetivos[]`: `id`, `nome`, `tipo` (`objetivo`, `reserva_emergencia`), `descricao`, `valor_alvo`, `data_alvo` (`AAAA-MM`), `modelo_reserva` (`3`, `6`, `12`, `personalizado`), `meses_reserva`, `valor_fixo_reserva`, `status` (`ativo`, `pausado`, `concluido`), `guardado`, `falta`, `progresso`, `media_mensal`, `meses_restantes`, `valor_planejado_mes`, `previsao_conclusao`, `criado_em`
- `POST /objetivos/` — objetivo: `nome`, `valor_alvo`, `data_alvo` (depois deste mês), `descricao`; reserva: `tipo: reserva_emergencia`, `modelo_reserva`, `meses_reserva` e/ou `valor_fixo_reserva` (personalizado), `data_alvo` opcional. Uma reserva por usuário (400 em `erros.tipo`). Nos dois, `ja_guardado` opcional (só na criação): dinheiro guardado antes do app; vira um aporte de origem `saldo_inicial` que não sai do saldo do mês
- `GET /objetivos/{id}/` — o mesmo + `historico[]` (`id`, `tipo` `aporte`/`resgate`, `valor`, `data`, `origem` `manual`/`guardar_todo_mes`/`exclusao`/`saldo_inicial`)
- `PATCH /objetivos/{id}/` — `tipo` não muda; `status` só `ativo`/`pausado` (`concluido` é calculado)
- `DELETE /objetivos/{id}/` — o guardado volta ao saldo (resgate de origem `exclusao` hoje) e o objetivo sai por exclusão lógica
- `POST /objetivos/{id}/aportes/` e `/resgates/` — body: `valor`, `data` opcional → objetivo com histórico; 400 em `erros.valor` acima do saldo atual do mês (aporte) ou do guardado (resgate). No aporte, `tira_do_saldo: false` registra dinheiro que já estava guardado antes (origem `saldo_inicial`): não confere nem mexe no saldo do mês
- `GET /objetivos/media/?valor_alvo&data_alvo` → `media_mensal`, `meses_restantes` (prévia do formulário, não salva)
- `GET /objetivos/reserva/alvo/?modelo&meses&valor_fixo` → `gastos_fixos_atuais`, `valor_alvo`, `ja_existe`
- `POST /objetivos/simular/` — body: `renda` opcional (padrão: rendas do mês), `itens[]` (`objetivo`, `percentual`; soma ≤ 100) → `renda`, `sobra_do_mes`, `total`, `passa_da_sobra`, `itens[]` (`objetivo`, `percentual`, `valor_mes`, `termina_em`, `no_prazo`). Não salva
- `GET`/`PATCH /objetivos/guardar-todo-mes/` — `dia_lembrete` (1–28), `itens[]` (`objetivo`, `valor_planejado`); no PATCH, `itens` substitui a lista
- `GET /objetivos/guardar-todo-mes/confirmacoes/?mes=AAAA-MM` → `mes`, `data_lembrete`, `confirmacoes[]` (`objetivo`, `valor_planejado`, `situacao` `pendente`/`confirmado`/`outro_valor`/`nao_enviado`, `valor_enviado`)
- `POST /objetivos/guardar-todo-mes/confirmacoes/` — body: `objetivo`, `mes`, `situacao`, `valor_enviado` (só em `outro_valor`). Confirmar cria o aporte; corrigir troca o aporte do mês

Objetivo de outro usuário → 404 (ou 400 no body do plano e do simulador).

### Investimentos (J18–J20)

- `GET /investimentos/?status=ativo|encerrado|todos` (padrão `ativo`) → `investimentos[]`: `id`, `nome`, `tipo` (`renda_fixa`, `acao`, `fii`, `tesouro`, `cripto`, `fundo`, `outro`), `instituicao`, `valor_aplicado`, `valor_atual`, `resultado`, `rentabilidade` (%), `quantidade`, `data_aplicacao_inicial`, `observacao`, `status` (`ativo`, `encerrado`), `criado_em`
- `POST /investimentos/` — body: `nome`, `tipo`, `instituicao`, `valor_aplicado` (> 0), `valor_atual` (≥ 0), `quantidade`, `data_aplicacao_inicial` (não no futuro), `observacao`, `tira_do_saldo` (padrão `true`) → 201 com `historico`. Grava o aporte inicial (e uma atualização de valor se o atual for outro). Com `tira_do_saldo`, 400 em `erros.valor_aplicado` acima do saldo atual do mês da aplicação
- `GET /investimentos/{id}/` — o ativo + `historico[]` (`id`, `tipo` `aporte`/`resgate`/`atualizacao_valor`, `valor`, `data`, `tira_do_saldo`)
- `PATCH /investimentos/{id}/` — `nome`, `tipo`, `instituicao`, `quantidade`, `data_aplicacao_inicial`, `observacao`. `valor_aplicado`/`valor_atual` → 400 (use as movimentações)
- `DELETE /investimentos/{id}/` — exclusão lógica, para cadastro errado: o ativo e o que ele tirou do saldo deixam de contar
- `POST /investimentos/{id}/aportes/` — `valor`, `data`, `tira_do_saldo` (padrão `true`); 400 acima do saldo do mês quando tira do saldo
- `POST /investimentos/{id}/resgates/` — `valor`, `data`; 400 acima do valor atual. O aplicado cai na mesma proporção; o valor volta ao saldo do mês
- `POST /investimentos/{id}/atualizacoes/` — `valor_atual`, `data`; só a marcação, o saldo não muda
- `POST /investimentos/{id}/encerrar/` — resgata o valor atual (hoje) e encerra; o histórico fica. Ativo encerrado → 400 em movimentações
- `GET /investimentos/demonstrativo/` → `ativos[]` (só `ativo`), `totais` (`aplicado`, `atual`, `resultado`, `rentabilidade`), `distribuicao` com `tipo[]`, `ativo[]`, `instituicao[]` (`chave`, `nome`, `valor`, `percentual`; o último fecha 100%)

Ativo de outro usuário → 404. Sem `usuario` no payload. Regras em `docs/regras_negocio.md` §12.

### Painel inicial (J21)

- `GET /painel/?mes=AAAA-MM` (sem `mes`, o atual) → `mes`, `resumo` (`rendas`, `despesas`, `pagas`, `a_pagar`, `guardado`, `investido`, `saldo_atual`, `saldo_previsto`, `faturas`, `amigos` = quanto os amigos te devem, `vale` {`rendas`, `despesas`, `saldo`}), `categorias[]`, `proximas[]`, `seis_meses[]` (`mes`, `rendas`, `despesas`, `sobra`), `objetivos[]` (`id`, `nome`, `tipo`, `status`, `guardado`, `valor_alvo`, `progresso`), `carteira` (`totais`, `distribuicao`), `faturas[]` (`cartao`, `total`, `situacao`, `data_vencimento`), `amigos` (`resumo` e `amigos[]` com saldos). Valores como string decimal. 400 com mês inválido
- O layout (quadros, ordem, tamanho, tipo, modelo, quadrinhos e gráfico da carteira) é a preferência `GET`/`PATCH /auth/usuario/painel/` (acima)

Campos do payload em português (`valor`, `data_vencimento`, `usuario` nunca enviado pelo cliente — vem de `request.user`).

### Amigos e despesas compartilhadas (J26, J27)

`{id}` de amigo é o id da amizade (o que `GET /amigos/` devolve). Amigos veem um do outro só nome, e-mail e o que dividiram.

- `GET /amigos/` → `resumo` (`te_devem`, `voce_deve`, `aguardando`, `para_responder`), `amigos[]` (`id`, `nome`, `email`, `te_deve`, `voce_deve`, `aguardando`), `convites_enviados[]` (`id`, `email`, `criado_em`), `convites_recebidos[]` (`id`, `nome`, `email`, `criado_em`)
- `POST /amigos/convites/` — body: `email` → 200 sempre com a mesma `mensagem` (não revela se a conta existe; o próprio e-mail → 400). Convite para e-mail sem conta aparece para quem criar conta com ele
- `POST /amigos/convites/{id}/aceitar/`, `/recusar/` (quem foi convidado), `/cancelar/` (quem convidou)
- `POST /amigos/{id}/remover/` — o que aguardava resposta é cancelado e volta inteiro para quem lançou
- `GET /amigos/{id}/despesas/` → `amigo`, `te_deve`, `voce_deve`, `aguardando`, `despesas[]` (`id` da despesa quando `quem_lancou` = `voce`, senão da participação; `descricao`, `data`, `valor_total`, `parte`, `divisao`, `situacao`, `devido`), `acertos[]` (`valor`, `data`, `quem_recebeu`)
- `POST /amigos/{id}/acertos/` — body: `valor`, `data` (padrão hoje) → quem recebeu registra; 400 em `erros.valor` acima do devido. Não é renda
- `POST /despesas/` e `PATCH /despesas/{id}/` aceitam `compartilhamento`: `divisao` (`igual`, `renda`, `valor`, `amigo`), `amigos` (ids de amizade aceita), `partes` (`{id: valor}`, só em `valor`); `null` desfaz. A resposta (e `GET /despesas/{id}/`) traz `compartilhamento` (`divisao`, `sua_parte`, `participantes[]`: `amigo`, `valor_parte`, `percentual`, `situacao`, `respondido_em`). Mudar valor, data, forma, parcelas ou cartão refaz as partes e todos voltam a "aguardando". 400 em `erros.compartilhamento` (ex.: sem renda no mês na divisão por renda; compra do amigo fora do cartão; partes acima do total)
- `POST /despesas/simular-divisao/` — body: `valor`, `data`, `forma_pagamento`, `divisao`, `amigos`, `partes` → `sua_parte`, `partes[]` (`amigo` {`id`, `nome`}, `valor`, `percentual`). Não salva
- `GET /despesas/?mes=` traz em cada linha `valor` (a sua parte), `valor_cheio` (antes da divisão), `compartilhamento` (`divisao`, `lancado_por`, `participantes[]` com `nome` e `situacao`) e `de_amigo` (sua parte numa despesa de amigo; `id` é o da participação e não abre em `/despesas/{id}/`)
- `GET /compartilhadas/recebidas/` → `pedidos[]` (`id`, `de`, `despesa`, `divisao`, `sua_parte`, `percentual`, `categoria_sugerida`, `lembrete_enviado_em`)
- `POST /compartilhadas/{id}/reconhecer/` — body: `categoria` (sua); `POST /compartilhadas/{id}/nao-reconhecer/`
- `GET /compartilhadas/enviadas/` → `pedidos[]` aguardando (`id`, `para`, `despesa`, `parte`, `lembrete_enviado_em`); `POST /compartilhadas/{id}/lembrar/` (registra o lembrete)

### Contas bancárias (J28)

- `GET /contas-bancarias/` → `contas[]`: `id`, `banco`, `nome_banco`, `tipo` (`corrente`, `digital`, `poupanca`), `apelido`, `formatos` (`ofx`, `csv`, `pdf_conta`, `pdf_fatura`), `ultima_importacao`, `importacoes`, `falta_importar_mes`, `criado_em`
- `POST /contas-bancarias/` — body: `banco`, `tipo`, `apelido`; `GET`/`PATCH`/`DELETE /contas-bancarias/{id}/` (exclusão lógica; os lançamentos importados continuam)
- `GET /importacoes/bancos/` → `bancos[]` (`id`, `nome`, `formatos`). PDF só marcado para banco e tipo testados (nenhum por enquanto)

### Importação de extrato, fatura e planilha (J29)

- `POST /importacoes/` — multipart: `tipo` (`conta`, `fatura`, `planilha`), `conta` ou `cartao` (não na planilha), `periodo_inicio`, `periodo_fim` (opcionais na planilha: sem eles, vale o intervalo das datas lidas), `arquivo` (OFX, CSV ou .xlsx, até 10 MB; PDF → 400 com a dica de OFX/CSV) → 201 em revisão: `linhas[]` (`indice`, `data`, `descricao`, `valor`, `vira`, `situacao`, `selecionada`, `categoria`, `categoria_nome`, `investimento`, `compartilhamento`) e `totais` (`selecionados`, `despesas`, `entradas`, `a_receber`). O arquivo é descartado
  - `vira` na conta: `despesa`, `concilia_despesa`, `renda`, `concilia_renda`, `pagar_fatura`, `investimento`, `ignorar`; na fatura: `compra`, `concilia_parcela`, `estorno`, `pagamento_fatura`, `ignorar`; na planilha: `despesa`, `despesa_vale`, `renda`, `renda_vale`, `ignorar`
  - Planilha: lê todas as abas; o cabeçalho é achado nas 15 primeiras linhas. Colunas obrigatórias `data`, `descricao`, `valor`; opcionais `categoria`, `tipo` (entrada/saída), `forma` ("vale" vira `despesa_vale`/`renda_vale`). Sem coluna de tipo e sem valores negativos, tudo é saída. Datas em serial do Excel ou `dd/mm/aaaa`. Aba sem essas colunas, com nome de mês ("Janeiro", "Fev 2026"; sem ano, vale o ano do nome do arquivo ou o atual): lê os blocos com título "Despesa"/"Gastos" e "Ganhos"/"Receitas" (nome na coluna, valor na coluna "Valor", parcela "5/10" vai para a descrição) até a linha "Total"; lança no dia 1 do mês. Vêm desmarcados: blocos com título composto ("Despesa Rebeca"), valores negativos, a segunda aba do mesmo mês e meses futuros Categoria da planilha que não existe vem em `categoria_nome` e é criada ao confirmar
  - `situacao`: `novo`, `ja_lancado`, `concilia`, `paga_fatura`, `carteira`, `estorno`, `fora`. Tudo vem marcado, menos `ja_lancado` e `fora`
  - Na planilha, `POST /importacoes/` aceita também `mapeamento` (JSON, como na prévia), `salvar_modelo` e `nome_modelo` (salva ou atualiza o modelo com esse nome)
- `POST /importacoes/previa-planilha/` — multipart: `arquivo` (.xlsx ou CSV), `mapeamento` opcional (JSON), `sem_modelo` opcional → `abas[]` (`nome`, `mes`, `total_linhas`, `linhas`: até 30 linhas × 15 colunas), `ano` (do nome do arquivo), `sugestao` (mapeamento que a detecção automática entendeu ou um palpite), `modelo` (modelo salvo cujo cabeçalho bate, ou `null`), `automatico` (`quantidade`, `marcadas`), `usando` (`automatico`, `modelo`, `ajuste`), `mapeamento` (o usado, com `cabecalhos`), `resultado` (`quantidade`, `marcadas`, `exemplos[]`: `aba`, `data`, `descricao`, `valor`, `entrada`, `marcar`). Não salva nada
  - `mapeamento`: `aba_exemplo`, `ignorar_abas[]`, `ano`, `blocos[]` (até 10): `linha_cabecalho` (1 = primeira; 0 = sem cabeçalho), `coluna_descricao` (letra), `tipo` (`saida`, `entrada`, `sinal`, `coluna` + `coluna_tipo`, `colunas_separadas` + `coluna_entrada`/`coluna_saida`), `coluna_valor`, `data` (`coluna` + `coluna_data`, `aba` = mês do nome da aba no dia 1, `fixa` + `mes_fixo` `AAAA-MM`), `coluna_categoria`, `coluna_forma`, `coluna_parcela` (opcionais), `parar_em` (padrão `total`), `marcar`, `so_abas_parecidas` (só abas com o mesmo cabeçalho da aba de exemplo). Coluna que falta para o modo escolhido → 400 com o campo
- `GET /importacoes/modelos/` → `modelos[]` (`id`, `nome`, `mapeamento`, `criado_em`, `atualizado_em`); `DELETE /importacoes/modelos/{id}/` (exclusão lógica). Modelo de outro usuário → 404
- `GET /importacoes/{id}/`; `DELETE /importacoes/{id}/` (descarta a revisão)
- `PATCH /importacoes/{id}/linhas/{indice}/` — `data`, `descricao`, `valor`, `vira`, `categoria` (escolher uma limpa `categoria_nome`), `categoria_nome`, `investimento`, `selecionada`, `compartilhamento` (como na despesa)
- `POST /importacoes/{id}/marcar/` — body: `selecionada` (marcar ou desmarcar todas)
- `POST /importacoes/{id}/confirmar/` → `quantidade`, `compartilhadas`. Linha sem categoria (ou sem ativo, no aporte) → 400 com `erros.linhas` por índice; nada é gravado
- `GET /importacoes/` → histórico das confirmadas (período, conta ou cartão, `confirmada_em`, `quantidade`)

### Notificações (J31)

- `GET /notificacoes/` → `mensagem`, `notificacoes[]` (até 30, mais nova primeiro: `id`, `tipo`, `mensagem`, `rota`, `lida`, `lida_em`, `criado_em`), `nao_lidas` (contagem)
  - `tipo`: `convite_amizade`, `convite_aceito`, `convite_recusado`, `despesa_compartilhada`, `despesa_reconhecida`, `despesa_nao_reconhecida`
  - `rota`: caminho do SPA para onde o clique leva (hoje sempre `/amigos`, ou vazio)
- `POST /notificacoes/{id}/ler/` — marca uma como lida; de outro usuário → 404
- `POST /notificacoes/ler-todas/` — marca todas as não lidas do usuário

Criadas só por gatilhos reais (nenhuma de teste/mentira): convite de amizade recebido; convite aceito/recusado, para quem convidou; despesa compartilhada, para cada amigo (J27); reconhecida/não reconhecida, para quem lançou.
