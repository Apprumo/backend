# Jornadas do usuário

Mapa de produto para **backend e Angular**. Cada jornada é um objetivo do usuário (uma fatia). Telas, rotas do app, endpoints e campos ficam juntos.

Ordem de entrega: `docs/roadmap.md`. Regras: `docs/regras_negocio.md`. Contrato HTTP: `docs/api_rest.md`. Visual e pastas: `docs/frontend.md`. Fórmulas: `docs/calculos_financeiro.md`.

O front **não inventa** endpoint, campo ou cálculo. Se a jornada marca contrato como incompleto, a tela só entra depois do PLAN fechar `docs/api_rest.md`.

Prefixo da API: `/api/v1/`. Toda resposta JSON traz `mensagem` além do status (sucesso 200/201; validação 400 com `erros`; demais erros só `mensagem`). Dinheiro na API: string decimal (`"10.50"`). O Angular só formata BRL para exibir. Nunca enviar `usuario` / `usuario_id` / `user_id` no body.

---

## Como ler

| Selo | Significado |
|---|---|
| **Pronto no backend** | Endpoint e campos já existem; o Angular pode implementar a jornada |
| **Contrato parcial** | Rota listada em `docs/api_rest.md`, mas campos/verbos ainda não estão fechados |
| **Só domínio** | Existe em regras/modelagem; **não** há contrato HTTP completo — não implementar tela “de verdade” |

Rotas com `/` (ex.: `/entrar`) são do **Angular**. Rotas com `/auth/` ou `/despesas/` são da **API**.

---

## Mapa

| ID | Jornada | Fase | Selo | Rotas Angular |
|---|---|---|---|---|
| J1 | Cadastrar-se | MVP | Pronto no backend | `/cadastro` |
| J2 | Entrar | MVP | Pronto no backend | `/entrar` |
| J3 | Recuperar senha | MVP | Pronto no backend | `/recuperar`, `/recuperar/nova` |
| J4 | Sessão (renovar, sair) | MVP | Pronto no backend | (interceptor + layout) |
| J5 | Conta (ver / excluir) | MVP | Pronto no backend | `/conta` |
| J6 | Categorias | MVP | Contrato parcial | `/categorias` |
| J7 | Registrar despesa à vista | MVP | Contrato parcial | `/despesas`, `/despesas/nova` |
| J8 | Marcar despesa paga | MVP | Só domínio | `/despesas` |
| J9 | Registrar renda | MVP | Contrato parcial | `/rendas`, `/rendas/nova` |
| J10 | Ver saldo do mês | MVP | Só domínio | `/inicio` |
| J11 | Cadastrar cartão | Fase 2 | Contrato parcial | `/cartoes`, `/cartoes/novo` |
| J12 | Despesa no cartão | Fase 2 | Só domínio | `/despesas/nova` |
| J13 | Parcelar despesa | Fase 2 | Só domínio | `/despesas/nova` |
| J14 | Pagar parcela | Fase 2 | Só domínio | `/despesas/:id` |
| J15 | Objetivo (cofrinho) e aporte | Fase 3 | Só domínio | `/objetivos` |
| J16 | Planejamento e aporte necessário | Fase 3 | Só domínio | `/planejamentos` |
| J17 | Reserva de emergência | Fase 3 | Só domínio | `/reservas` |
| J18 | Cadastrar ativo | Fase 4 | Contrato parcial | `/investimentos`, `/investimentos/novo` |
| J19 | Movimentar ativo | Fase 4 | Só domínio | `/investimentos/:id` |
| J20 | Demonstrativo da carteira | Fase 4 | Contrato parcial | `/investimentos` |
| J21 | Dashboard | Fase 4 | Só domínio | `/inicio` |

Fora do roadmap atual (não desenhar tela agora): divisão de despesas entre usuários (`docs/regras_negocio.md` §7), importação de fatura PDF (§13).

---

## Shell do app (todas as jornadas autenticadas)

Depois de J1 ou J2, o usuário entra no layout logado.

**Pasta Angular:** `funcionalidades/` + `nucleo/` + `compartilhado/` (`docs/frontend.md`).

**Guard:** rota autenticada exige `access`. Sem token → `/entrar`.

**Interceptor:** `Authorization: Bearer <access>`. HTTP 401 → J4 (renovar). Se o refresh falhar → limpar tokens → `/entrar`.

**Nav (MVP visível):** Início, Despesas, Rendas, Categorias, Conta. **Nav (desabilitada até a fase):** Cartões (2), Objetivos / Planejamentos / Reservas (3), Investimentos (4).

**Header:** `nome` de `GET /auth/usuario/` (J5). Ação Sair dispara J4.

**Home autenticada hoje:** se J10 ainda não existir, `/inicio` é um placeholder (“em breve: despesas e saldo”), não uma tela de números inventados.

---

# MVP — autenticação

App backend: `apps/autenticacao/`. Pasta Angular: `funcionalidades/autenticacao/`.

## J1 — Cadastrar-se

**Selo:** pronto no backend.

**Objetivo:** criar conta e já ficar autenticado.

**Pré-condição:** visitante (sem JWT válido).

### Fluxo

1. Abre `/cadastro`.
2. Preenche nome, e-mail e senha.
3. Envia. API cria o usuário e devolve tokens.
4. Front guarda `access` e `refresh` (não a senha).
5. Vai para `/inicio` autenticado.

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/cadastro` | Formulário; link para `/entrar` | Enviar cadastro |

### Endpoints

| Método | Rota | Auth | Status |
|---|---|---|---|
| `POST` | `/auth/cadastro/` | não | 201, 400 |

### Campos

**Body**

| Campo | Tipo | Obrigatório | Notas |
|---|---|---|---|
| `nome` | string | sim | máx. 150 no model |
| `email` | e-mail | sim | único; identificador de login |
| `senha` | string | sim | write-only; mínimo 8 caracteres |

**Resposta 201:** `mensagem`, `id`, `nome`, `email`, `criado_em`, `access`, `refresh`.

`senha` **nunca** volta no JSON. Body com `usuario_id` / `id` é ignorado.

### Estados

- Validação 400: `mensagem` + `erros` por campo (e-mail duplicado, senha curta).
- Loading no botão; não reenviar enquanto pendente.

### Fora desta jornada

Verificação de e-mail, 2FA, login social (`docs/plans/PLAN-autenticacao-jwt.md`).

---

## J2 — Entrar

**Selo:** pronto no backend.

**Objetivo:** autenticar quem já tem conta.

**Pré-condição:** visitante. Usuário excluído logicamente não entra (401).

### Fluxo

1. Abre `/entrar`.
2. Preenche e-mail e senha.
3. 200 → guarda tokens → `/inicio`.
4. Credencial errada → mensagem genérica (não revelar se o e-mail existe).

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/entrar` | Formulário; links para `/cadastro` e `/recuperar` | Entrar |

### Endpoints

| Método | Rota | Auth | Status |
|---|---|---|---|
| `POST` | `/auth/login/` | não | 200, 400, 401 |

### Campos

**Body:** `email`, `senha`.

**Resposta 200:** `mensagem`, `access`, `refresh`.

**401:** `{"mensagem": "E-mail ou senha inválidos."}`

### Estados

- 400: campo inválido (e-mail malformado).
- 401: a mesma mensagem para senha errada, e-mail inexistente ou conta excluída.

---

## J3 — Recuperar senha

**Selo:** pronto no backend.

**Objetivo:** definir nova senha sem estar logado.

### Fluxo

1. Em `/entrar`, clica em “Esqueci a senha”.
2. Em `/recuperar`, informa o e-mail e solicita.
3. Se **não** houver conta: 404 com `mensagem` “Não encontramos uma conta vinculada a este e-mail.” — a tela mostra isso. Nenhum e-mail é enviado.
4. Se houver conta: 200 com `mensagem` e a API envia um e-mail com o link `{FRONTEND_URL}/recuperar/nova?token=...`.
5. O usuário abre o link → tela `/recuperar/nova` (token já na query). Informa a nova senha.
6. Front chama `POST /auth/recuperacao/confirmar/` com `token` e `nova_senha`.
7. 200 → `/entrar` para entrar com a senha nova. Tokens antigos vão à blacklist.

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/recuperar` | Campo e-mail; link para `/entrar` | Solicitar |
| `/recuperar/nova` | Nova senha (token da query) | Confirmar |

### Endpoints

| Método | Rota | Auth | Status |
|---|---|---|---|
| `POST` | `/auth/recuperacao/` | não | 200, 400, 404, 503 |
| `POST` | `/auth/recuperacao/confirmar/` | não | 200, 400 |

### Campos

**Solicitar — body:** `email`.

**Solicitar — 200:** `mensagem` (link enviado).

**Solicitar — 404:** `{"mensagem": "Não encontramos uma conta vinculada a este e-mail."}`

**Confirmar — body**

| Campo | Tipo | Notas |
|---|---|---|
| `token` | string | o da query do e-mail (`uid.token`); o Angular lê `queryParamMap`, não o MIME cru do terminal |

O e-mail vai em HTML (link clicável). Com `EMAIL_BACKEND=console`, o terminal imprime quoted-printable (`token=3D` e `=` no fim da linha) — isso **não** é o token. Clique no link do cliente de e-mail, ou use SMTP.
| `nova_senha` | string | write-only; mínimo 8 |

**Confirmar — 200:** `mensagem`. **400:** `{"mensagem": "Token inválido ou expirado."}` (ou `mensagem` + `erros` de campo).

### Fora desta jornada

Não logar o usuário automaticamente após a troca.

---

## J4 — Sessão (renovar e sair)

**Selo:** pronto no backend.

**Objetivo:** manter a sessão sem pedir senha de novo; encerrar de propósito.

Não é uma tela própria. Vive no interceptor e no botão Sair do layout.

### Renovar

| Método | Rota | Body | Resposta |
|---|---|---|---|
| `POST` | `/auth/refresh/` | `refresh` | 200: `mensagem`, `access` e `refresh` (rotação; o anterior vai à blacklist) |

401 `{"mensagem": "Refresh inválido ou expirado."}` (ou `"Refresh inválido."`) → limpar storage → `/entrar`.

### Sair

| Método | Rota | Body | Resposta |
|---|---|---|---|
| `POST` | `/auth/sair/` | `refresh` | 200: `mensagem` |

401: `{"mensagem": "Refresh inválido ou expirado."}` — no cliente, ainda assim limpar tokens e ir para `/entrar`.

---

## J5 — Conta (ver e excluir)

**Selo:** pronto no backend.

**Objetivo:** ver quem está logado; excluir a conta (lógico).

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/conta` | `nome`, `email`, `criado_em` | Sair (J4); excluir conta (confirmação) |

### Endpoints

| Método | Rota | Auth | Status |
|---|---|---|---|
| `GET` | `/auth/usuario/` | Bearer | 200, 401 |
| `POST` | `/auth/usuario/excluir/` | Bearer | 200, 401 |

**Resposta GET:** `mensagem`, `id`, `nome`, `email`, `criado_em`.

**Excluir:** sem body. 200 com `mensagem`. Linha permanece no banco (`excluido=True`). JWT na blacklist. Front → `/entrar`. Não há `DELETE` físico.

Não há endpoint de editar nome/e-mail nesta fase.

---

# MVP — financeiro

App backend: `apps/financeiro/`. Pasta Angular: `funcionalidades/financeiro/`.

`docs/api_rest.md` hoje só lista `GET`/`POST` de categorias, despesas e rendas **sem campos**. Abaixo: o que o domínio já exige (`docs/regras_negocio.md`, `docs/modelagem_de_dados.md`) e o que **não** pode ir para o front até o PLAN fechar o contrato.

Isolamento: listagens só do `request.user`. Exceção futura: despesa compartilhada (não é MVP).

---

## J6 — Categorias

**Selo:** contrato parcial.

**Objetivo:** ter categorias próprias para classificar despesas. Toda despesa **obriga** categoria (`docs/regras_negocio.md` §3). Por isso esta jornada vem **antes** de J7.

**Pré-condição:** autenticado (J1/J2).

### Fluxo

1. Abre `/categorias` (ou cai aqui ao tentar criar despesa sem nenhuma categoria).
2. Cria uma categoria.
3. Reutiliza nas próximas despesas. Categoria **não** define limite nem valor.

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/categorias` | Lista das categorias do usuário | Nova categoria |
| `/categorias` (vazio) | “Nenhuma categoria. Crie uma para lançar despesas.” | Criar |

### Endpoints (listados)

| Método | Rota | Auth |
|---|---|---|
| `GET` | `/categorias/` | Bearer |
| `POST` | `/categorias/` | Bearer |

### Campos (domínio — fechar no PLAN / `api_rest.md`)

Modelagem ainda **não** descreve a entidade Categoria. O PLAN precisa fechar pelo menos um identificador visível (ex.: nome). Sem limite financeiro. Sem `usuario` no body.

CRUD além de listar/criar (`GET` detalhe, `PATCH`, exclusão lógica) **não** está no contrato.

### Fora desta jornada

Orçamento por categoria, cores, categorias globais do sistema.

---

## J7 — Registrar despesa à vista

**Selo:** contrato parcial.

**Objetivo:** lançar uma despesa do próprio usuário, com categoria, valor e vencimento.

**Pré-condição:** autenticado; pelo menos uma categoria (J6). **Não** inclui cartão nem parcelamento (J12, J13).

### Fluxo (`docs/fluxos_financeiros.md`)

Usuário cria despesa → validação no backend → salva → backend recalcula saldo (o front **não** calcula).

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/despesas` | Lista do período (mês); valor, vencimento, categoria, status, tipo | Nova; abrir detalhe (quando o contrato tiver `GET /despesas/{id}/`) |
| `/despesas` (vazio) | “Nenhuma despesa neste mês.” | Nova despesa |
| `/despesas/nova` | Formulário | Salvar → volta à lista |

### Endpoints (listados)

| Método | Rota | Auth |
|---|---|---|
| `GET` | `/despesas/` | Bearer |
| `POST` | `/despesas/` | Bearer |

`GET`/`PATCH`/`DELETE` por id são o padrão CRUD (`docs/padrao_crud.md`), mas **ainda não** estão em `docs/api_rest.md`.

### Campos de domínio (`docs/modelagem_de_dados.md` + §4)

O PLAN deve expor em pt-BR (nomes JSON a confirmar no contrato):

| Conceito | Origem | Notas de tela |
|---|---|---|
| `valor` | modelagem / `api_rest.md` | string decimal; obrigatório |
| categoria | modelagem | UUID da categoria do usuário; obrigatório |
| data de vencimento | modelagem; exemplo `data_vencimento` em `api_rest.md` | obrigatório |
| tipo | regras §4.1 | `fixa` (recorrente) ou `variavel` (pontual) |
| status de pagamento | modelagem + §4.2 | na criação: não paga, salvo se o contrato permitir já criar paga |
| `usuario` | modelagem | **nunca** no body |

Lista: não somar valores no cliente. Totais vêm de J10 quando existir.

### Regras visíveis na tela

- Fixa: aluguel, internet, assinatura, condomínio (exemplos).
- Variável: lazer, compras, manutenção, alimentação eventual.
- Não paga entra nas obrigações; **não** entra no saldo efetivamente pago (`docs/calculos_financeiro.md`, J8, J10).

### Fora desta jornada

Cartão, parcelas, divisão entre usuários, exclusão (quando o contrato tiver `DELETE` lógico).

---

## J8 — Marcar despesa como paga

**Selo:** só domínio.

**Objetivo:** alternar paga / não paga. O backend atualiza status e recalcula saldo (`docs/fluxos_financeiros.md`).

**Pré-condição:** J7. Contrato HTTP **ausente** — não há verbo de pagamento em `docs/api_rest.md`.

### Fluxo (quando o contrato existir)

1. Na lista ou no detalhe, marca paga (ou desfaz).
2. API persiste o status.
3. Lista e saldo (J10) refletem o backend. Front **não** subtrai o valor localmente.

### Telas

Reusa `/despesas` (chip ou interruptor) e, se houver, `/despesas/:id`.

Estados visuais: pago → `--apprumo-cor-sucesso`; pendente → `--apprumo-cor-aviso` (`docs/frontend.md`). Sem terceira cor de marca.

### Endpoint

A definir no PLAN (ex.: `PATCH` no recurso ou `@action` de negócio). Só depois de entrar em `docs/api_rest.md`.

### Campos de domínio

Status: paga | não paga. Alteração manual pelo usuário (§4.2).

---

## J9 — Registrar renda

**Selo:** contrato parcial.

**Objetivo:** lançar renda fixa ou extra no mês.

**Pré-condição:** autenticado.

### Fluxo

Criar renda → validação → salva → cálculos no backend. Alteração/exclusão (quando existirem) atualizam saldo e relatórios na hora (§6.2).

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/rendas` | Lista do mês; valor, tipo, mês de referência | Nova renda |
| `/rendas/nova` | Formulário | Salvar |

### Endpoints (listados)

| Método | Rota | Auth |
|---|---|---|
| `GET` | `/rendas/` | Bearer |
| `POST` | `/rendas/` | Bearer |

### Campos de domínio (`docs/modelagem_de_dados.md` + §6)

| Conceito | Notas |
|---|---|
| `valor` | string decimal |
| tipo | `fixa` (salário, pensão, aposentadoria — recorrente nos meses seguintes) ou `extra` (freelance, bônus, comissão — só o mês) |
| mês de referência | período da renda; nenhuma renda fora de período válido (§14.1) |
| `usuario` | nunca no body |

### Fora desta jornada

Editar/excluir até o contrato listar os verbos. Não calcular “total de rendas” no cliente (J10).

---

## J10 — Ver saldo do mês

**Selo:** só domínio.

**Objetivo:** ver os totais do mês sem calcular no Angular.

**Pré-condição:** J7 e J9 no ar (senão a tela só mostra vazio/zero vindos da API, nunca contas locais).

Não existe rota de saldo em `docs/api_rest.md`. **Não** inventar `GET /saldo/` no front.

### O que a tela deve **exibir** (quando a API existir)

Cálculos obrigatórios por mês (`docs/regras_negocio.md` §9.1 e `docs/calculos_financeiro.md`):

| Informação na tela | Fórmula (só backend) |
|---|---|
| Total de rendas | serviço `financeiro` |
| Total de despesas | serviço `financeiro` |
| Despesas pagas | serviço `financeiro` |
| Despesas não pagas | serviço `financeiro` |
| Saldo atual | rendas − despesas pagas − valores guardados |
| Saldo previsto | rendas totais − despesas futuras |
| Comprometido | parcelas futuras + despesas não pagas |

Elementos que o cálculo deve considerar quando as fases existirem: parcelamentos, despesas compartilhadas, rendas fixas/extras, status de pagamento, valores guardados, planejamentos (§9.2).

**Não misturar na mesma cifra:** saldo de caixa, reserva guardada e patrimônio investido (`docs/regras_negocio.md` §12.5).

### Telas (proposta)

| Rota | O que mostra |
|---|---|
| `/inicio` | Mês selecionável; cards dos totais acima; atalhos para `/despesas` e `/rendas` |

Até o contrato existir, `/inicio` permanece placeholder (shell).

---

# Fase 2 — cartões e parcelamentos

Apps: `apps/cartoes/`, `apps/parcelamentos/`. Pasta Angular: `funcionalidades/cartoes/` (parcelas podem viver junto da despesa em `financeiro/`).

---

## J11 — Cadastrar cartão

**Selo:** contrato parcial.

**Objetivo:** ter um ou mais cartões. Despesa no cartão **não** é à vista (§8.1).

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/cartoes` | Lista: limite, fechamento, vencimento | Novo cartão |
| `/cartoes/novo` | Formulário | Salvar |

### Endpoints (listados)

| Método | Rota | Auth |
|---|---|---|
| `GET` | `/cartoes/` | Bearer |
| `POST` | `/cartoes/` | Bearer |

### Campos de domínio (`docs/modelagem_de_dados.md`)

| Conceito | Notas |
|---|---|
| limite | Decimal; string na API |
| dia de fechamento | |
| dia de vencimento | |
| `usuario` | nunca no body |

Nome/bandeira do cartão **não** estão na modelagem — só entram se o PLAN os adicionar aos docs.

Importação de fatura PDF é §13 (futuro), não esta jornada.

---

## J12 — Despesa no cartão

**Selo:** só domínio.

**Objetivo:** lançar despesa vinculada a um cartão (J11 + J7).

Não há campo `cartao` em `docs/api_rest.md`. A tela de `/despesas/nova` só ganha o seletor de cartão quando o contrato existir.

À vista vs cartão deve ser distinguível na lista.

---

## J13 — Parcelar despesa

**Selo:** só domínio.

**Objetivo:** ao criar (à vista ou no cartão), informar parcelas; o backend gera as parcelas (§5, `docs/fluxos_financeiros.md`).

### O que o usuário informa

- número total de parcelas
- data da primeira parcela

### O que o backend gera (o front não gera linha)

Cada parcela: valor proporcional ao total; mesmo identificador de parcelamento; um mês; status de pagamento **individual**.

Cartão parcelado segue as mesmas regras (§8.1).

Arredondamento e divisão de centavos: só em serviço, quando o PLAN fechar a fórmula (`docs/calculos_financeiro.md`).

---

## J14 — Pagar parcela

**Selo:** só domínio.

**Objetivo:** pagar **uma** parcela. As outras não mudam. Futuras continuam independentes (§5.3).

Tela: detalhe da despesa/parcelamento (`/despesas/:id` ou rota de parcelas — a fechar no PLAN).

Endpoint e campos: a fechar. Recalcular saldo no backend, não no cliente.

---

# Fase 3 — objetivos, planejamento, reserva

Apps: `apps/objetivos/`, `apps/planejamento/`, `apps/reservas/`. Pastas Angular: `objetivos/`, e (quando o front criar) planejamentos/reservas — hoje `docs/frontend.md` lista `objetivos/` e `reservas/`.

**Invariante:** guardar dinheiro **não** é despesa. Reduz saldo disponível; continua no patrimônio (`docs/regras_negocio.md` §10.1, §11.7).

Nenhum aporte pode ultrapassar o saldo disponível do mês. Essa validação é do backend; a tela só mostra o erro.

Não há endpoints desses recursos em `docs/api_rest.md`.

---

## J15 — Objetivo (cofrinho) e aporte

**Selo:** só domínio.

**Objetivo:** criar cofrinho e aportar na mão (automático/distribuição 100% ficam para o PLAN, se o MVP da fase incluir).

### Telas (proposta)

| Rota | O que mostra | Ações |
|---|---|---|
| `/objetivos` | Lista: nome, alvo, acumulado, % concluído | Novo; aportar |
| `/objetivos/novo` | Formulário | Salvar |
| `/objetivos/:id` | Progresso + histórico de aportes do objetivo | Aportar |

### Campos do objetivo (§10.2, modelagem)

| Conceito | Notas |
|---|---|
| nome | obrigatório |
| valor alvo | Decimal |
| descrição | opcional |
| valor atual | **calculado/atualizado no backend** (não editar na mão na tela de cadastro) |
| status | modelagem; valores a fechar no PLAN |

### Aporte manual (§10.4)

| Conceito | Notas |
|---|---|
| valor | |
| objetivo | vínculo; não enviar `usuario` |
| mês e ano de referência | |

Efeito: reduz saldo disponível do mês; aumenta acumulado do objetivo.

Tela de progresso (§10.3): valor acumulado e percentual — **vindos da API**, não `acumulado/alvo` no cliente se a API já mandar o percentual (se mandar só os dois valores, o PLAN deve decidir se o % vai no payload; até lá não inventar fórmula no Angular).

Excluir objetivo não apaga histórico de aportes (§10.9). Histórico consultável por mês e por objetivo.

---

## J16 — Planejamento e aporte necessário

**Selo:** só domínio.

**Objetivo:** meta com prazo; ver quanto aportar por mês.

Fórmula do backend (`docs/regras_negocio.md` §11.4):

`AporteMensalNecessario = (ValorObjetivo − ValorAtual) / QuantidadeDeMeses`

Progresso (§11.8): `(ValorAtual / ValorObjetivo) × 100` — só no backend.

### Telas (proposta)

| Rota | O que mostra |
|---|---|
| `/planejamentos` | Lista: nome, tipo, alvo, atual, data alvo, status, % |
| `/planejamentos/novo` | Formulário |
| `/planejamentos/:id` | Restante, % , previsão de conclusão, aporte mensal necessário, aportes |

### Campos (§11.3)

| Campo | Descrição |
|---|---|
| Nome | identificação |
| Tipo | categoria do planejamento |
| Valor alvo | desejado (não negativo, §11.11) |
| Valor atual | acumulado (backend) |
| Data alvo | conclusão desejada |
| Descrição | opcional |
| Status | ativo, pausado ou concluído |

Concluído quando valor atual ≥ valor alvo (§11.12). Aporte manual: valor, data, vínculo ao planejamento (§11.5.1).

Tipos de exemplo (§11.1): emergência, veículo, viagem, entrada de imóvel, etc. Reserva de emergência **detalhada** é J17.

---

## J17 — Reserva de emergência

**Selo:** só domínio.

**Objetivo:** definir e acompanhar a reserva. App `reservas`.

### Modalidades (§11.9) — o backend escolhe o alvo; a tela só exibe

| Modalidade | O que o usuário informa | O que a API devolve |
|---|---|---|
| Simplificada | valor mínimo desejado (ex.: 3000.00) | o próprio alvo |
| Por sobrevivência | meses de segurança | `DespesasFixasMensais × MesesDeSeguranca` |
| Híbrida | valor mínimo + meses | o **maior** entre simplificada e sobrevivência |

Tela proposta: `/reservas`. Sem calcular despesa fixa × meses no Angular.

---

# Fase 4 — investimentos e dashboard

App: `apps/investimentos/`. Pasta Angular: `funcionalidades/investimentos/`.

Investimento **não** é despesa. Aporte na carteira reduz caixa; resgate aumenta caixa; atualização de valor **não** mexe no caixa (§12.1, `docs/fluxos_financeiros.md`).

Cálculos só em `apps/investimentos`. Angular só exibe.

---

## J18 — Cadastrar ativo

**Selo:** contrato parcial (`GET`/`POST /investimentos/` listados).

**Objetivo:** registrar um ativo da carteira (cadastro manual; sem corretora/Open Finance nesta fase).

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/investimentos` | Lista + entra o demonstrativo (J20) | Novo ativo |
| `/investimentos/novo` | Formulário do ativo | Salvar |

### Campos do ativo (§12.2, modelagem)

| Campo | Obrigatório | Notas |
|---|---|---|
| nome | sim | ex.: Tesouro Selic, PETR4 |
| tipo | sim | `renda_fixa`, `acao`, `fii`, `tesouro`, `cripto`, `fundo`, `outro` |
| instituicao | sim | texto livre (corretora/banco) |
| valor_aplicado | sim | custo; string decimal |
| valor_atual | sim | marcação informada pelo usuário |
| quantidade | não | cotas/ações |
| data_aplicacao_inicial | não | |
| observacao | não | regras; não está na tabela curta da modelagem — confirmar no PLAN |
| status | sim | `ativo` ou `encerrado` |

Sem `usuario_id` no body.

### Fora desta jornada

Dividendos, preço médio automático, importação de nota, gráfico avançado (§12.6).

---

## J19 — Movimentar ativo (aporte, resgate, atualização)

**Selo:** só domínio.

**Objetivo:** alterar posição ou marcação. `docs/api_rest.md` cita movimentações “no recurso do ativo, em pt-BR”, **sem** path fechado.

### Telas

`/investimentos/:id` — posição + histórico. Ações: aportar, resgatar, atualizar valor.

### Movimentação (modelagem + §12.3)

| Campo | Notas |
|---|---|
| tipo | `aporte`, `resgate`, `atualizacao_valor` |
| valor | string decimal |
| data | |

| Tipo | Caixa | Posição |
|---|---|---|
| aporte | débito; exige saldo disponível | sobe `valor_aplicado` e `valor_atual` |
| resgate | crédito | reduz posição; não resgatar acima de `valor_atual` |
| atualizacao_valor | não mexe | só corrige `valor_atual` |

Não apagar histórico ao encerrar o ativo.

---

## J20 — Demonstrativo da carteira

**Selo:** contrato parcial (rota existe; payload a detalhar no PLAN).

**Objetivo:** ver totais, rentabilidade e distribuição **já calculados**.

### Endpoint (listado)

| Método | Rota | Auth | Notas |
|---|---|---|---|
| `GET` | `/investimentos/demonstrativo/` | Bearer | somente leitura |

### O que a tela mostra (a API deve devolver, §12.4)

- lista de ativos `ativo`: aplicado, atual, resultado, rentabilidade %
- totais: aplicado, atual, resultado (`atual − aplicado`)
- rentabilidade da carteira: `(atual − aplicado) / aplicado` (0 se aplicado = 0)
- distribuição % por tipo e por ativo, sobre o **valor atual**

Arredondamento: 2 casas, `ROUND_HALF_UP`. Soma da distribuição pode ser ajustada no último item para fechar 100% — no backend.

**Patrimônio investido** = soma dos `valor_atual` com status `ativo`. **Não** entra no saldo de caixa (J10).

---

## J21 — Dashboard

**Selo:** só domínio (`docs/roadmap.md` Fase 4). Sem endpoints.

**Objetivo:** visão do mês + carteira, **sem** misturar cifras.

Quando existir, `/inicio` pode passar a ser o dashboard: blocos separados para saldo de caixa (J10), valores guardados (J15–J17) e patrimônio investido (J20). Patrimônio total só se a API enviar esse campo (`docs/calculos_financeiro.md`); o front não soma os três.

---

## Invariantes de toda jornada autenticada

- Filtro `usuario=request.user`. 404/403 se o id for de outro usuário.
- Exclusão só lógica (`docs/auditoria.md`).
- Trilha: `criado_em` / `criado_por` na criação; `atualizado_em` / `atualizado_por` só na edição — em geral **não** no formulário do usuário.
- Erro de isolamento e de “não encontrado”: não vazar dado de outro tenant.

---

## Como usar no dia a dia

1. Escolher **uma** jornada (ex.: J6, depois J7 — não as duas misturadas no mesmo PLAN).
2. `/nova-feature` no backend: fechar contrato em `docs/api_rest.md` (portão) + testes + API.
3. No repo Angular: as telas desta jornada, serviços HTTP, estados vazio/erro, sem cálculo de saldo.
4. Só então a próxima linha do mapa.

Auth (J1–J5) já pode ir para o Angular **agora**. Financeiro espera o PLAN de categorias/despesas/rendas fechar campos e verbos.
