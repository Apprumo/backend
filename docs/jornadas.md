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
| **Pronto (API e telas)** | Endpoint, campos e telas do Angular já existem |
| **Contrato parcial** | Rota listada em `docs/api_rest.md`, mas campos/verbos ainda não estão fechados |
| **Só frontend** | Não envolve API; só o repositório Angular |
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
| J6 | Categorias | MVP | Pronto (API e telas) | `/categorias` |
| J7 | Registrar despesa (à vista, conta a pagar) | MVP | Pronto (API e telas) | `/despesas`, `/despesas/nova`, `/despesas/:id` |
| J8 | Marcar paga / tirar a marca | MVP | Pronto (API e telas) | `/despesas` |
| J9 | Registrar renda | MVP | Pronto (API e telas) | `/rendas`, `/rendas/nova`, `/rendas/:id` |
| J10 | Ver saldo do mês | MVP | Pronto (API e telas) | `/inicio` |
| J11 | Cadastrar cartão | Fase 2 | Pronto (API e telas) | `/cartoes`, `/cartoes/novo`, `/cartoes/:id/editar` |
| J12 | Despesa no cartão | Fase 2 | Pronto (API e telas) | `/despesas/nova` |
| J13 | Parcelar despesa | Fase 2 | Pronto (API e telas) | `/despesas/nova` |
| J14 | Pagar parcela | Fase 2 | Pronto (API e telas) | `/despesas/:id/parcelas` |
| J15 | Objetivo e aporte | Fase 3 | Pronto (API e telas) | `/objetivos`, `/objetivos/novo`, `/objetivos/:id` |
| J16 | Reserva de emergência | Fase 3 | Pronto (API e telas) | `/objetivos/reserva` |
| J17 | Simulador e guardar todo mês | Fase 3 | Pronto (API e telas) | `/objetivos` (abas) |
| J18 | Cadastrar ativo | Fase 4 | Pronto (API e telas) | `/investimentos`, `/investimentos/novo`, `/investimentos/:id/editar` |
| J19 | Movimentar ativo | Fase 4 | Pronto (API e telas) | `/investimentos/:id` |
| J20 | Demonstrativo da carteira | Fase 4 | Pronto (API e telas) | `/investimentos` |
| J21 | Painel inicial personalizável | Fase 4 | Pronto (API e telas) | `/inicio` |
| J22 | Personalizar aparência | Transversal | Pronto (API e telas) | `/conta/aparencia` |
| J23 | Instalar o app (PC, Android, iPhone) | Transversal | Só frontend | (todas) |
| J24 | Acesso rápido (biometria / senha do celular) | Transversal | Só domínio | `/entrar`, `/conta` |
| J25 | Fatura do cartão | Fase 2 | Pronto (API e telas) | `/cartoes/:id` |
| J26 | Amigos | Fase 5 | Pronto (API e telas) | `/amigos` |
| J27 | Despesa compartilhada e acertos | Fase 5 | Pronto (API e telas) | `/despesas/nova`, `/despesas/:id`, `/amigos` |
| J28 | Contas bancárias | Fase 5 | Pronto (API e telas) | `/contas`, `/contas/nova`, `/contas/:id/editar` |
| J29 | Importar extrato ou fatura | Fase 5 | Pronto (API e telas) | `/importar`, `/importar/revisar/:id` |

Referência visual de todas as telas: protótipo "Apprumo — apresentação do produto" (https://claude.ai/artifact/2ePHjuC2MBYcfvTJvSRGZy). O protótipo usa dados de exemplo; regra e cálculo valem o que está aqui e em `docs/regras_negocio.md`.

Fora do roadmap atual (não desenhar tela agora): uso sem internet com sincronização (§15).

---

## Shell do app (todas as jornadas autenticadas)

Depois de J1 ou J2, o usuário entra no layout logado.

**Pasta Angular:** `funcionalidades/` + `nucleo/` + `compartilhado/` (`docs/frontend.md`).

**Guard:** rota autenticada exige `access`. Sem token → `/entrar` (no celular, `/boas-vindas`).

**Interceptor:** `Authorization: Bearer <access>`. HTTP 401 → J4 (renovar). Se o refresh falhar → limpar tokens → `/entrar`.

**Nav (ordem final):** Início, Despesas, Rendas, Categorias, Cartões, Contas bancárias, Amigos, Objetivos, Investimentos, Importar extrato; separado: Minha conta, Aparência, Sair. Itens de fases ainda não entregues ficam desabilitados.

**Padrões de tela (todas):**

- Ação é sempre **botão** (inclusive "Voltar para …"). Nada de texto clicável que leva para outra tela.
- Linha de tabela que abre detalhe muda de fundo no hover e leva o cursor de mão; a linha inteira é clicável e tem também o botão "Editar" com ícone de lápis.
- Telas por mês (início, despesas, rendas, cartão) têm o **seletor de mês**: ‹ mês › e um calendário de mês/ano. Abre no mês atual. Mês sem dados mostra o estado vazio com as ações de lançar ou importar.
- Criar categoria, adicionar amigo, corrigir linha importada, registrar acerto e confirmar exclusão abrem **modal**.
- Datas: campo de calendário que também aceita digitar. Mês de referência: seletor de mês e ano.
- Observação curta abaixo da descrição (ex.: situação do compartilhamento) é uma etiqueta com **cantos arredondados, não circular** (raio pequeno, ~6 px). Situação na coluna própria continua como etiqueta arredondada.

**Celular (PWA, J23):** mesmas telas, mesmas ações e mesmas regras do computador, com navegação de app:

- **Barra de abas fixa embaixo:** Início · Despesas · **+** · Cartões · Objetivos. A aba da tela atual fica destacada.
- **+** abre uma folha de baixo para cima com: Nova despesa, Nova renda, Importar extrato, Novo objetivo e Cancelar (fecha também tocando fora).
- **☰ (três barras, no canto superior esquerdo)** abre a gaveta de **módulos** pela esquerda: Dia a dia (Início, Despesas, Rendas, Categorias, Cartões, Contas bancárias, Importar extrato), Planejar (Objetivos, Investimentos), Pessoas (Amigos, com o número de pedidos). O módulo atual fica destacado. Fecha no X ou tocando fora.
- **Foto do perfil (canto superior direito)** abre o painel de **perfil e configurações** pela direita, sem módulos: nome e e-mail; Personalização (Aparência, Personalizar início, que abre o início já no modo de personalizar); Conta e segurança (Dados da conta, Senha e acesso rápido, Instalar o app); Sair.
- **Barra do topo:** nas telas principais, ☰ + logo à esquerda; sino de avisos (pedidos de amigos) e foto do perfil à direita. Nas telas internas, só "‹ <tela anterior>"; o botão "Voltar para …" do computador vira essa seta.
- Tabelas viram lista de cartões; colunas numéricas levam o nome da coluna antes do valor. Modais abrem de baixo para cima. Área de toque mínima de 44 px.
- **Porta de entrada:** quem abre o app sem sessão vê **Boas-vindas** (Entrar, Criar conta grátis, Esqueci a senha). Entrar e Criar conta têm "‹ Voltar" para as boas-vindas; Sair (no painel do perfil) leva para Entrar.
- Início no celular: ver J21.

**Header:** `nome` de `GET /auth/usuario/` (J5). Ação Sair dispara J4.

**Home autenticada hoje:** `/inicio` é o painel personalizável (J21): números de `GET /painel/?mes=` e layout da preferência do painel.

**Entregue no código (MVP):** barra lateral com os módulos (computador) e gaveta pelo ☰ (celular); foto do perfil abre o painel de perfil (Aparência, Dados da conta, Sair); abas Início · Despesas · + · Cartões · Objetivos (Objetivos abre "em breve"; Cartões desde a Fase 2); a folha do + tem Nova despesa, Nova renda e Nova categoria (Importar extrato e Novo objetivo entram com as fases deles); boas-vindas no celular. Ainda não: sino de avisos, "‹ Voltar" nas telas de entrar e cadastro.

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
3. Se **não** houver conta: 404 com `mensagem` “Não encontramos uma conta vinculada a este e-mail.”
4. Se houver conta: 200 e e-mail com `{FRONTEND_URL}/recuperar/nova#token=...` (pedido novo invalida o link anterior).
5. Angular lê o token (hash ou query), tira da barra (`replaceUrl`) e guarda só em memória.
6. `POST /auth/recuperacao/confirmar/` com `token` e `nova_senha`.
7. 200 → `/entrar`. JWT refresh na blacklist. Token de reset cai porque a senha mudou.

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/recuperar` | Campo e-mail; link para `/entrar` | Solicitar |
| `/recuperar/nova` | Nova senha (token já fora da URL) | Confirmar |

### Endpoints

| Método | Rota | Auth | Status |
|---|---|---|---|
| `POST` | `/auth/recuperacao/` | não | 200, 400, 404, 429, 503 |
| `POST` | `/auth/recuperacao/confirmar/` | não | 200, 400, 429 |

### Campos

**Solicitar — body:** `email`.

**Solicitar — 200:** `mensagem`. **404:** conta inexistente. **429:** throttle.

**Confirmar — body**

| Campo | Tipo | Notas |
|---|---|---|
| `token` | string | do hash `#token=` (ou query antiga); o front não deixa na URL |
| `nova_senha` | string | write-only; validadores Django + mínimo 8 |

**Confirmar — 200:** `mensagem`. **400:** token inválido/expirado (1 h) ou senha fraca.

Auditoria do fluxo: `docs/auditoria_recuperacao_senha.md`.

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

### Expiração por inatividade (§2.3)

- **Implementado.** `access` dura **5 min** e `refresh` **30 min**. Como já existe rotação, cada renovação devolve um `refresh` novo com mais 30 min. Resultado: a sessão cai entre 25 e 30 min depois da última chamada à API.
- O Angular renova o `access` enquanto o app estiver em uso (no 401 o interceptor chama `/auth/refresh/`, como já faz).
- Tokens ficam em `localStorage` (antes: `sessionStorage`), para sobreviver a fechar e reabrir o app (principalmente no iPhone). Com janela de 30 min, o risco de um token esquecido no aparelho fica pequeno.
- Sessão expirada → `/entrar`, já oferecendo o acesso rápido (J24) se o dispositivo tiver.
- Configuração em `SIMPLE_JWT` (`config/settings.py`); tokens no `ServicoAuth` do frontend.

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

Isolamento: listagens só do `request.user`. Exceção: despesa compartilhada entre amigos (J27, `docs/permissoes.md`).

---

## J6 — Categorias

**Selo:** pronto (API e telas). Contrato: `docs/api_rest.md` § Categorias.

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
| modal "Nova categoria" | Nome | Criar; cancelar |

A categoria também pode ser criada no formulário da despesa: a última opção da lista é "+ Adicionar nova categoria…", que abre o mesmo modal e já seleciona a nova categoria.

### Endpoints (listados)

| Método | Rota | Auth |
|---|---|---|
| `GET` | `/categorias/` | Bearer |
| `POST` | `/categorias/` | Bearer |
| `GET`/`PATCH`/`DELETE` | `/categorias/{id}/` | Bearer |

### Campos

`nome` (até 80, único por usuário sem diferenciar maiúsculas). Sem limite financeiro. Sem `usuario` no body. Excluir é lógico e é recusado (400) se houver despesas na categoria. Renomear é na própria lista.

### Fora desta jornada

Orçamento por categoria, cores, categorias globais do sistema.

---

## J7 — Registrar despesa

**Selo:** pronto (API e telas) para à vista e conta a pagar. Contrato: `docs/api_rest.md` § Despesas.

**Objetivo:** lançar uma despesa do próprio usuário, com forma de pagamento, categoria, valor e data. Ver e editar as do mês.

**Pré-condição:** autenticado; pelo menos uma categoria (J6, ou criada no próprio formulário). Cartão e parcelado: J12, J13. Compartilhar: J27.

### Fluxo (`docs/fluxos_financeiros.md`)

Usuário cria despesa → validação no backend → salva → backend recalcula saldo (o front **não** calcula).

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/despesas` | Seletor de mês; totais (total do mês na sua parte, já pagas, a pagar, amigos te devem); filtros Todas / A pagar / Pagas / Compartilhadas; tabela: descrição (com etiqueta do compartilhamento), categoria, data, forma, valor (e "sua parte"), situação | Importar extrato; nova despesa; marcar paga / tirar a marca (J8); editar |
| `/despesas` (mês vazio) | “Nenhum lançamento em <mês>.” | Importar extrato; nova despesa |
| `/despesas/nova` | Formulário + resumo ao lado | Salvar; cancelar |
| `/despesas/:id` | Mesmo formulário preenchido | Salvar; excluir (confirmação em modal) |

### Formulário

| Campo | Notas |
|---|---|
| Forma de pagamento | cartões de escolha: À vista (Pix, débito ou dinheiro, já paga) · Conta a pagar · No cartão · Parcelado |
| Descrição | obrigatório |
| Valor | string decimal; "Valor total" no parcelado |
| Categoria | lista do usuário + "Adicionar nova categoria…" no fim (modal) |
| Data | rótulo muda: data do pagamento (à vista), vencimento (conta a pagar), data da compra (cartão/parcelado); calendário que aceita digitar |
| Repetição | Só desta vez (`variavel`) ou Fixa, todo mês (`fixa`) |
| Cartão | só no cartão e parcelado (J12) |
| Número de parcelas | campo numérico 2–48, só no parcelado (J13) |
| Despesa compartilhada | interruptor (J27) |

Não existe a caixa "já está paga": à vista sempre é paga, conta a pagar começa a pagar.

O resumo ao lado explica o efeito da forma escolhida; no parcelado mostra o valor das parcelas e da última (centavos), **vindos da API** (`simular` ou resposta do POST) quando o contrato existir.

### Campos de domínio (`docs/modelagem_de_dados.md` + §4)

| Conceito | Notas |
|---|---|
| `valor` | string decimal; obrigatório |
| categoria | UUID da categoria do usuário; obrigatório |
| forma de pagamento | `a_vista`, `conta_a_pagar`, `cartao`, `parcelado` |
| data | obrigatório |
| repetição | `fixa` ou `variavel` |
| situação | calculada pela API: `paga`, `a_pagar`, `atrasada` |
| `usuario` | **nunca** no body |

Lista: não somar valores no cliente. Totais vêm da API.

### Fora desta jornada

Cartão, parcelas, compartilhamento (J12, J13, J27).

---

## J8 — Marcar despesa como paga

**Selo:** pronto (API e telas): `POST /despesas/{id}/pagar/` e `/desfazer-pagamento/`, com `mes` (a fixa é paga mês a mês).

**Objetivo:** alternar paga / não paga. O backend atualiza status e recalcula saldo (`docs/fluxos_financeiros.md`).

**Pré-condição:** J7.

### Fluxo (quando o contrato existir)

1. Na lista ou no detalhe, "Marcar como paga" ou "Tirar marca de paga". Despesa à vista **não tem botão**: já nasce paga.
2. API persiste o status.
3. Lista e saldo (J10) refletem o backend. Front **não** subtrai o valor localmente.

### Telas

Reusa `/despesas` (chip ou interruptor) e, se houver, `/despesas/:id`.

Estados visuais: Paga → `--apprumo-cor-sucesso`; A pagar → neutro; Atrasada (vencimento passado, calculado pela API) → `--apprumo-cor-perigo` (`docs/frontend.md`).

### Endpoint

`POST /despesas/{id}/pagar/` e `POST /despesas/{id}/desfazer-pagamento/` (body: `mes`, `AAAA-MM`). À vista → 400. A resposta traz a `situacao` do mês; a lista troca o botão (✓ marcar / ↺ tirar a marca) e o resumo é pedido de novo.

### Campos de domínio

Status: paga | não paga; "atrasada" é calculada. Alteração manual pelo usuário, exceto à vista (§4.3).

---

## J9 — Registrar renda

**Selo:** pronto (API e telas). Contrato: `docs/api_rest.md` § Rendas. Editar, excluir e encerrar a fixa em `/rendas/:id`.

**Objetivo:** lançar renda fixa ou extra no mês.

**Pré-condição:** autenticado.

### Fluxo

Criar renda → validação → salva → cálculos no backend. Alteração/exclusão (quando existirem) atualizam saldo e relatórios na hora (§6.2).

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/rendas` | Seletor de mês; lista do mês: descrição, valor, tipo, mês de referência | Nova renda; editar |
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
| mês de referência | seletor de mês e ano (sem dia); nenhuma renda fora de período válido (§16.1) |
| `usuario` | nunca no body |

### Fora desta jornada

Não calcular “total de rendas” no cliente: o total vem de `GET /resumo-mes/` (J10).

---

## J10 — Ver saldo do mês

**Selo:** pronto (API e telas): `GET /resumo-mes/?mes=AAAA-MM`.

**Objetivo:** ver os totais do mês sem calcular no Angular.

**Pré-condição:** J7 e J9 no ar (senão a tela só mostra vazio/zero vindos da API, nunca contas locais).

Rota: `GET /resumo-mes/` (`docs/api_rest.md` § Resumo do mês). **Não** inventar outra rota de saldo no front.

### O que a tela deve **exibir** (quando a API existir)

Cálculos obrigatórios por mês (`docs/regras_negocio.md` §9.1 e `docs/calculos_financeiro.md`):

| Informação na tela | Fórmula (só backend) |
|---|---|
| Total de rendas | serviço `financeiro` |
| Total de despesas | serviço `financeiro` |
| Despesas pagas | serviço `financeiro` |
| Despesas não pagas | serviço `financeiro` |
| Saldo atual | rendas − despesas pagas − guardado no mês − investido no mês |
| Saldo previsto | rendas − total de despesas − guardado − investido no mês |
| Comprometido | parcelas futuras + despesas não pagas |

Elementos que o cálculo deve considerar quando as fases existirem: parcelamentos, despesas compartilhadas, rendas fixas/extras, status de pagamento, valores guardados, aportes em investimento que tiram do saldo (§9.2).

**Não misturar na mesma cifra:** saldo de caixa, reserva guardada e patrimônio investido (`docs/regras_negocio.md` §12.5).

### Telas (proposta)

| Rota | O que mostra |
|---|---|
| `/inicio` | Mês selecionável; cards dos totais acima; atalhos para `/despesas` e `/rendas` |

No celular: saldo previsto em destaque no topo, os outros números num carrossel e um quadro por vez (Gastos por categoria · Próximas a pagar) por abas. O painel personalizável (J21) reorganiza isso depois.

---

# Fase 2 — cartões e parcelamentos

Apps: `apps/cartoes/`, `apps/parcelamentos/`. Pasta Angular: `funcionalidades/cartoes/` (parcelas podem viver junto da despesa em `financeiro/`).

---

## J11 — Cadastrar cartão

**Selo:** pronto (API e telas). Contrato: `docs/api_rest.md` § Cartões e fatura. A lista mostra, por cartão, a fatura atual e o limite disponível (calculados).

**Objetivo:** ter um ou mais cartões. Despesa no cartão **não** é à vista (§4.1, §8).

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
| `GET`/`PATCH`/`DELETE` | `/cartoes/{id}/` | Bearer |

### Campos de domínio (`docs/modelagem_de_dados.md`)

| Conceito | Notas |
|---|---|
| nome | ex.: Cartão Roxo |
| final | 4 dígitos, opcional; nunca o número completo, validade ou código |
| limite | Decimal; string na API |
| dia de fechamento | |
| dia de vencimento | |
| `usuario` | nunca no body |

Na lista, cada cartão é um bloco clicável inteiro (sem texto-link dentro) que abre a fatura (J25). Editar e excluir ficam na tela do cartão.

Importação de fatura é J29.

---

## J12 — Despesa no cartão

**Selo:** pronto (API e telas). A despesa entra nas despesas do **mês da fatura** e é paga junto com a fatura (não tem "marcar paga" própria). Fixa no cartão (assinatura) repete em toda fatura até encerrar.

**Objetivo:** lançar despesa no cartão (J11 + J7), forma "No cartão".

O formulário mostra o seletor de cartão (com o dia de fechamento). A compra entra na fatura pela regra de fechamento (§8.2): depois do fechamento, cai na fatura seguinte.

À vista vs cartão deve ser distinguível na lista (coluna Forma mostra o nome do cartão).

---

## J13 — Parcelar despesa

**Selo:** pronto (API e telas). Valores do resumo: `POST /parcelamentos/simular/` antes de salvar. Depois de salvar, o app abre a tela das parcelas.

**Objetivo:** forma "Parcelado": informar valor total, número de parcelas (campo numérico 2–48), data da compra e cartão; o backend gera as parcelas (§5, `docs/fluxos_financeiros.md`).

### O que o backend gera (o front não gera linha)

Cada parcela: total ÷ n truncado em centavos, com a **diferença na última**; mesmo identificador de parcelamento; na fatura do mês em que vence; status de pagamento **individual**.

O resumo do formulário mostra "1ª a (n−1)ª parcela" e "nª parcela" com os valores vindos da API.

---

## J14 — Pagar parcela

**Selo:** pronto (API e telas): `GET /despesas/{id}/parcelas/`, `POST …/pagar-proxima/` e `POST …/desfazer-ultima/` (tira a marca da última paga).

**Objetivo:** pagar **uma** parcela. As outras não mudam. Futuras continuam independentes (§5.3).

Tela: `/despesas/:id/parcelas`, aberta pela compra parcelada na lista de despesas ou na fatura do cartão (J25). Mostra pagas, já pago e falta pagar, e a tabela: parcela, fatura, vencimento, valor, situação (Paga, Atrasada, Próxima parcela, Parcela futura).

Botão "Pagar parcela" na próxima; nas futuras, "Pagar próxima parcela" (paga sempre a primeira em aberto, §5.3). Editar a compra: `/despesas/:id`.

Endpoints em `docs/api_rest.md` § Despesa no cartão e parcelas. Parcela da fatura paga conta como paga. Saldo recalculado no backend, não no cliente.

---

# Fase 3 — objetivos

App: `apps/objetivos/` (planejamento e reserva deixaram de ser apps separados). Pasta Angular: `funcionalidades/objetivos/`.

**Invariante:** guardar dinheiro **não** é despesa. Reduz saldo disponível; continua no patrimônio (`docs/regras_negocio.md` §10.1).

Nenhum aporte pode ultrapassar o saldo disponível do mês. Essa validação é do backend; a tela só mostra o erro.

Endpoints em `docs/api_rest.md` § Objetivos e reserva de emergência.

---

## J15 — Objetivo e aporte

**Selo:** pronto (API e telas). Contrato: `docs/api_rest.md` § Objetivos e reserva de emergência. Guardado, média, progresso e previsão vêm da API; aporte limitado ao saldo atual do mês.

**Objetivo:** dizer quanto e quando; ver quanto guardar por mês; aportar e resgatar.

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/objetivos` (aba "Meus objetivos") | Blocos clicáveis por objetivo: nome, guardado de alvo, barra de progresso, quanto por mês | Novo objetivo; nova reserva (J16) |
| `/objetivos/novo` | Nome, valor alvo, data alvo (mês e ano), descrição; mostra a média mensal calculada | Salvar |
| `/objetivos/:id` | Guardado, falta, progresso, média por mês (recalculada), previsão, histórico | Campo de valor + "Guardar"; "Resgatar dinheiro"; editar; excluir |

Sem link de texto para outra tela: a navegação é pelo bloco inteiro ou por botões.

### Regras visíveis (§10)

- Média mensal = (alvo − guardado) / meses restantes, recalculada a cada aporte ou resgate. Vem da API.
- Aporte acima do saldo disponível e resgate acima do guardado: 400 com a mensagem no campo.
- Excluir devolve o guardado ao saldo e mantém o histórico.

---

## J16 — Reserva de emergência

**Selo:** pronto (API e telas). A reserva é um objetivo de tipo `reserva_emergencia` (uma por usuário); o alvo acompanha os gastos fixos atuais.

**Objetivo:** criar, se quiser, a reserva pronta. É um objetivo do tipo `reserva_emergencia` (§11.1).

### Tela

`/objetivos/reserva` — explicação do que é a reserva; modelos 3 meses (básica), 6 meses (a mais indicada), 12 meses (renda instável) ou Personalizar (meses e/ou valor fixo; vale o maior); gastos fixos atuais e alvo calculado (da API); data opcional (com data, mostra a média mensal).

Detalhe: igual a `/objetivos/:id`, com o modelo da reserva.

---

## J17 — Simulador e guardar todo mês

**Selo:** pronto (API e telas). Simulador não salva; confirmações do guardar todo mês geram o aporte do mês.

### Aba "Simulador"

Renda do mês (preenchida pela API, editável só na simulação) e % por objetivo. A API devolve por objetivo: valor por mês, quando termina, se fica no prazo; e o total, com aviso se passa da sobra do mês. Nada é salvo. "Usar estes valores no Guardar todo mês" leva para a outra aba.

### Aba "Guardar todo mês"

Valor por objetivo e dia do lembrete (1–28). No mês, "Confirmações de <mês>": por objetivo, Confirmar <valor> · Enviei outro valor (campo) · Não enviei; depois, Corrigir. Só o confirmado vira aporte (§11.3).

---

# Fase 4 — investimentos e dashboard

App: `apps/investimentos/`. Pasta Angular: `funcionalidades/investimentos/`.

Investimento **não** é despesa. Aporte na carteira reduz caixa; resgate aumenta caixa; atualização de valor **não** mexe no caixa (§12.1, `docs/fluxos_financeiros.md`).

Cálculos só em `apps/investimentos`. Angular só exibe.

---

## J18 — Cadastrar ativo

**Selo:** pronto (API e telas). Contrato: `docs/api_rest.md` § Investimentos. Observação entrou no ativo. Na edição, aplicado e atual não mudam (só por movimentação).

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

Dividendos, preço médio automático, importação de nota, gráfico avançado (§12.8).

---

## J19 — Movimentar ativo (aporte, resgate, atualização)

**Selo:** pronto (API e telas). Rotas: `POST /investimentos/{id}/aportes/`, `/resgates/`, `/atualizacoes/`, `/encerrar/`. Encerrar resgata o valor atual e mantém o histórico; excluir é só para cadastro errado.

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

**Selo:** pronto (API e telas). Payload em `docs/api_rest.md` § Investimentos; gráfico salvo em `grafico_carteira` da preferência do painel.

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

### Gráfico

Botão "Personalizar gráfico" abre o painel: tipo (pizza, rosca, meia-lua, barras, tabela), agrupar por (tipo, ativo, instituição), cores (do tema, vibrante, suave, escolher cores) e mostrar valores / porcentagens. Salvo na preferência do painel (J21, §14.6). Ganho verde e perda vermelha sempre.

Tabela de ativos: linha inteira clicável (hover), abre `/investimentos/:id`. No cadastro e no aporte, caixa "Tirar do saldo do mês da aplicação" (§12.6).

---

## J21 — Painel inicial personalizável

**Selo:** pronto (API e telas). `GET /painel/?mes=` (números) + preferência do painel (layout). Regras: `docs/regras_negocio.md` §14.5. Importar extrato e acertos com amigos aparecem na Fase 5.

**Objetivo:** ver o mês num painel montado do jeito do usuário, sem misturar cifras.

### Tela `/inicio`

- Cabeçalho: saudação, seletor de mês, botões Importar extrato, Personalizar painel, + Nova despesa.
- Grade de quadros (resumo do mês, gastos por categoria, rendas e despesas 6 meses, próximas a pagar, objetivos, carteira, faturas dos cartões, acertos com amigos).
- Blocos separados para caixa (J10), guardado (J15–J17) e patrimônio investido (J20). Patrimônio total só se a API enviar.

### Personalizar

- "Personalizar painel" entra no modo edição: cada quadro ganha uma barra com ⠿ (arrastar), ← →, tamanho (1/3, 1/2, 2/3, linha inteira), Ocultar, Tipo, Modelo e "Mostrar valores e porcentagens".
- Painel no topo: "Adicionar quadro" (os ocultos), Restaurar padrão, Concluir.
- No resumo do mês: lista dos quadrinhos com caixa de visível, ↑ ↓ (e arrastar), Destaque (um só) e Largo.
- Tipos e modelos por quadro: tabela do §14.5.
- Cores dos gráficos e das tabelas seguem a paleta (J22).

### No celular

Mesma preferência, outra apresentação (§14.5): número em destaque grande no topo, os outros quadrinhos num carrossel, abas com os gráficos/listas visíveis (um por vez, com o tipo e o modelo salvos). "Personalizar" abre a lista: números do topo (ligar, ↑ ↓, ★ destaque) e gráficos (ligar, ↑ ↓, tipo, modelo). Não tem tamanho.

### Endpoints

`GET /painel/?mes=` (números) e `GET`/`PATCH /auth/usuario/painel/` (layout). Arrastar só muda a ordem no cliente até salvar; ao concluir, `PATCH`. A preferência é da conta: ao abrir o início em outro aparelho, o app busca de novo e mostra a mesma configuração.

# Transversal — aparência e plataformas

Não dependem de fase financeira. Ordem: `docs/roadmap.md`.

---

## J22 — Personalizar aparência

**Selo:** pronto (API e telas). Regras: `docs/regras_negocio.md` §14. Contrato: `docs/api_rest.md` § Preferências da conta.

**Objetivo:** escolher modo (claro / escuro / seguir o sistema) e as cores do app, valendo em todos os dispositivos.

**Pré-condição:** autenticado (J1/J2). A tela fica dentro de Conta (J5).

### Fluxo

1. Em `/conta/aparencia`, vê o modo e a paleta salvos.
2. Escolhe o modo e um tema. Cada tema mostra a paleta: primária, tons e as 7 cores de gráfico. No "Personalizado", escolhe a cor principal e as 7 cores dos gráficos (ou "Gerar a partir da cor principal").
3. **O app inteiro muda na hora** (menu, fundo, cartões, textos, botões, tabelas e gráficos), no computador e no celular. Não há caixa de pré-visualização: a própria tela é a prévia. Nada está salvo ainda.
4. Enquanto houver mudança não salva, uma faixa avisa: "Você está vendo a nova aparência. Ela ainda não foi salva", com Descartar e Salvar.
5. "Salvar aparência": o backend valida (§14.4) e a preferência passa a valer na conta, em todos os aparelhos (§14.1).
6. "Descartar mudanças": volta para a aparência salva. "Voltar ao padrão" coloca modo `sistema` e paleta `azul` no rascunho; também precisa salvar.
7. **Sair com mudança não salva** (qualquer link: menu, voltar, abas, gaveta de módulos): abre o aviso "A nova aparência ainda não foi salva", explicando que, se sair, o app volta para a aparência anterior. Opções: Salvar e sair · Sair sem salvar · Continuar editando.

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/conta/aparencia` | modo; temas Azul, Ardósia (da marca), Verde, Roxo, Laranja, Grafite e Personalizado, cada um com a paleta à mostra; na personalizada, cor principal + 7 cores de gráfico e aviso de contraste; faixa de "não salvo" | Salvar aparência; descartar mudanças; voltar ao padrão; aviso ao sair sem salvar |

### Endpoints

| Método | Rota | Auth | Status |
|---|---|---|---|
| `GET` | `/auth/usuario/aparencia/` | Bearer | 200 (preferência salva ou o padrão), 401 |
| `PATCH` | `/auth/usuario/aparencia/` | Bearer | 200, 400 (`erros` por campo), 401 |

### Campos

| Campo | Obrigatório | Notas |
|---|---|---|
| modo | sim | `claro`, `escuro`, `sistema` |
| paleta | sim | lista fechada ou `personalizada` |
| cor_primaria | se `personalizada` | `#RRGGBB`; contraste mínimo 4,5:1 com o branco (texto dos botões) |
| cores_graficos | não | 7 × `#RRGGBB`, só na `personalizada`; sem elas, geradas da primária |

### Estados

- Sem preferência salva: `GET` devolve o padrão (não é 404).
- 400 de contraste ou formato: mensagem da API no campo da cor.
- Falha ao salvar: mantém a aparência anterior e mostra o erro.

### No Angular

- Paletas como blocos em `src/estilos/tokens.css` (`[data-paleta="verde"]`); modo escuro pela classe `.dark` que já existe. Nenhuma tela usa cor fixa.
- Cada paleta define só `--apprumo-paleta-primaria` e `--apprumo-grafico-1` a `-7`; os tons (`--primary`, `--secondary`, `--accent`, `--ring`, `--sidebar-*`, `--chart-*`) saem dela por `color-mix` em `tokens.css`, sempre pela mesma regra, no claro e no escuro.
- Cor personalizada: o front só sobrescreve `--apprumo-paleta-primaria` e `--apprumo-grafico-*` no `<html>` (`ServicoTema`, `nucleo/servico-tema.ts`).
- Rascunho × salva: o `ServicoTema` guarda a salva (da API) e o rascunho (prévia). A guarda `guardaAparenciaSalva` (canDeactivate) abre o aviso ao sair; fechar a aba com mudança pendente pede confirmação do navegador. Ao sair da conta, o cache local é limpo.
- A última preferência fica em cache local (`localStorage`) e é aplicada no `index.html` antes do Angular carregar, para não piscar o tema padrão. Depois do login, vale a do backend.
- Telas sem login (`/entrar`, `/cadastro`) usam o cache do dispositivo ou o padrão.

### Fora desta jornada

Fonte, tamanho de texto, raio dos cantos; cores de sucesso, perigo e aviso.

---

## J23 — Instalar o app (PC, Android, iPhone)

**Selo:** só frontend (sem endpoint).

**Objetivo:** usar o Apprumo como app instalado, com ícone e tela cheia, sem loja de aplicativos.

| Plataforma | Como o usuário instala |
|---|---|
| PC (Chrome / Edge) | ícone "Instalar" na barra de endereço |
| Android | Chrome → "Instalar app"; ou APK próprio (TWA) instalado direto, sem Play Store |
| iPhone / iPad | Safari → Compartilhar → "Adicionar à Tela de Início" |

Requisitos: HTTPS, manifest, ícones, service worker que guarda **só os arquivos do app** (nenhuma resposta da API). Detalhes: frontend `docs/hospedagem.md`.

### Fora desta jornada

Usar com dados sem internet (`docs/regras_negocio.md` §15, futuro). Publicar em Play Store / App Store.

---

## J24 — Acesso rápido com biometria ou senha do celular

**Selo:** só domínio. Regras: `docs/regras_negocio.md` §2.4. Padrão: WebAuthn (passkey).

**Objetivo:** entrar sem digitar e-mail e senha, confirmando com o desbloqueio do próprio aparelho (digital, rosto ou PIN).

**Pré-condição para ativar:** logado com e-mail e senha naquele dispositivo (J2).

### Fluxo — ativar

1. Depois do login com senha (ou em `/conta`), o app oferece "Ativar acesso rápido neste dispositivo".
2. O backend gera as opções de registro (desafio de uso único).
3. O aparelho pede a biometria/PIN e cria a passkey. A chave privada fica no aparelho.
4. O Angular envia a resposta; o backend valida e guarda só a chave pública.

### Fluxo — entrar

1. Em `/entrar`, botão "Entrar com biometria" (aparece só se o navegador suportar).
2. O usuário toca no botão (o iPhone exige um toque; não abre sozinho ao carregar a página).
3. O aparelho pede a biometria/PIN e assina o desafio.
4. O backend valida e devolve `access` e `refresh`, igual ao login com senha.
5. Falhou ou cancelou: o formulário de e-mail e senha continua ali.

### Telas

| Rota | O que mostra | Ações |
|---|---|---|
| `/entrar` | formulário atual + "Entrar com biometria" | entrar com senha; entrar com biometria |
| `/conta` | lista de dispositivos com acesso rápido (nome, último uso) | ativar neste dispositivo; renomear; remover |

### Endpoints (proposta — fechar no PLAN e em `docs/api_rest.md`)

| Método | Rota | Auth | Notas |
|---|---|---|---|
| `POST` | `/auth/acesso-rapido/registro/opcoes/` | Bearer | devolve as opções WebAuthn (desafio) |
| `POST` | `/auth/acesso-rapido/registro/` | Bearer | body: resposta do aparelho + `nome_dispositivo`; 201 |
| `POST` | `/auth/acesso-rapido/entrar/opcoes/` | não | devolve o desafio |
| `POST` | `/auth/acesso-rapido/entrar/` | não | body: assinatura do aparelho → 200 `mensagem`, `access`, `refresh`; 401 se inválida; 429 no limite |
| `GET` | `/auth/acesso-rapido/` | Bearer | lista do próprio usuário |
| `POST` | `/auth/acesso-rapido/<id>/excluir/` | Bearer | exclusão lógica |

### Requisitos técnicos

- Só funciona em HTTPS e fica presa ao domínio do frontend (RP ID). **Definir o domínio final antes de ativar**: se o endereço da Vercel mudar, as passkeys antigas param de funcionar e cada usuário precisa ativar de novo.
- A API (em outro domínio) valida com `origin` = URL do frontend e `rp_id` = domínio do frontend. Ambos via variável de ambiente.
- Backend: biblioteca WebAuthn para Python (ex.: `webauthn`). Frontend: API nativa `navigator.credentials`, sem biblioteca. Dependência nova: pedir OK no PLAN.
- Limite de tentativas igual ao da recuperação de senha (429).

### Fora desta jornada

Entrar sem nunca ter senha (cadastro só com passkey). Login social. 2FA.

---

# Fase 2 (complemento) — fatura

## J25 — Fatura do cartão

**Selo:** pronto (API e telas). Regras: `docs/regras_negocio.md` §8.2. Abre na fatura atual (ou no `?mes=`). "Amigos te devem" é 0 até J27; "Importar fatura" chega com J29.

**Objetivo:** ver e pagar a fatura do mês de um cartão, sabendo o que é de amigos.

### Tela `/cartoes/:id`

- Cabeçalho: nome, final, "Editar cartão" (botão com lápis), seletor do mês da fatura.
- À esquerda: o cartão, limite, comprometido, fechamento e vencimento.
- À direita: fatura do mês com situação (aberta, fechada · a pagar, paga, atrasada), total, a sua parte, amigos te devem; "Marcar fatura como paga" / "Tirar marca de paga"; "Importar fatura" (J29).
- Abaixo: **lançamentos da fatura** (data, descrição com observação, categoria, de quem, valor) e o total. Compra parcelada abre as parcelas (J14); compra compartilhada abre a despesa (J27).
- As parcelas de um parcelamento **não** aparecem soltas nesta tela; só quando se abre a compra.

---

# Fase 5 — amigos, contas bancárias e importação

## J26 — Amigos

**Selo:** pronto (API e telas). Contrato: `docs/api_rest.md` § Amigos e despesas compartilhadas. Regras: `docs/regras_negocio.md` §7.1, §7.5. Convite para e-mail sem conta fica guardado e aparece quando a pessoa entra com esse e-mail. O lembrete fica registrado (sem e-mail por enquanto).

### Tela `/amigos`

| Área | O que mostra | Ações |
|---|---|---|
| Topo | Amigos te devem, aguardando reconhecer, você deve, para você responder | + Adicionar amigo (modal: e-mail; explica convite e privacidade) |
| Aba "Amigos e saldos" | Lista de amigos com saldo; convites enviados; ao escolher um amigo: te deve, aguardando, você deve e as despesas divididas (linha clicável) | Registrar acerto (modal: valor, data); remover amigo (confirmação); cancelar convite |
| Aba "Para você reconhecer" | Pedidos recebidos: quem, despesa, total, divisão, sua parte, o que acontece ao reconhecer | Reconheço esta despesa; Não reconheço |
| Aba "Aguardando os amigos" | Despesas que você dividiu sem resposta | Lembrar |

Convite: a resposta é sempre "Convite enviado", exista ou não a conta.

---

## J27 — Despesa compartilhada e acertos

**Selo:** pronto (API e telas). Regras: `docs/regras_negocio.md` §7.2 a §7.5. Cálculos: `docs/calculos_financeiro.md`. No body da despesa: `compartilhamento` (`divisao`, `amigos`, `partes`); `null` desfaz.

### No formulário de despesa (J7)

- Interruptor "Despesa compartilhada".
- "Com quem?": amigos aceitos (seleção múltipla) + "Adicionar amigo".
- "Como dividir?": Meio a meio / Partes iguais · % da renda · Valor de cada um · Compra do amigo (só no cartão e parcelado).
- Tabela das partes: Você (a sua parte) e cada amigo (vai te dever). Na % da renda, cada amigo mostra só a porcentagem. Em "valor de cada um", campos por amigo; erro se passar do total. As partes vêm de `POST /despesas/simular-divisao/`.
- Aviso do que acontece: o amigo recebe o pedido; a despesa fica "Aguardando <nome> reconhecer".
- Resumo: "Entra nas suas despesas" e "A receber de amigos". Botão: "Salvar e enviar para <nomes>".

### Editar

- Faixa no topo com a situação: reconhecida em <data> (verde) ou aguardando (amarelo).
- Mudar valor, data ou divisão avisa que o amigo precisa reconhecer de novo.
- Excluir avisa que sai das despesas dos amigos.

### Na lista de despesas

Etiqueta abaixo da descrição (cantos arredondados, não circular): "Com Ana Lima · meio a meio · Ana reconheceu", "Com Ana e Bruno · % da renda · aguardando…", "Compra do Bruno Reis no seu cartão · Bruno reconheceu". Valor total com "sua parte" (ou "não entra no seu total") embaixo. Filtro "Compartilhadas".

### Acertos

Em `/amigos`, "Registrar acerto": valor (sugerido o devido) e data. Não vira renda.

---

## J28 — Contas bancárias

**Selo:** pronto (API e telas). Regras: `docs/regras_negocio.md` §13.1. Nenhum PDF testado ainda: todos os bancos leem OFX e CSV.

| Rota | O que mostra | Ações |
|---|---|---|
| `/contas` | Uma caixa por conta: apelido, tipo e banco, formatos aceitos, último extrato importado, quantidade importada, aviso se falta importar o mês | + Nova conta; Importar extrato; Editar conta |
| `/contas/nova`, `/contas/:id/editar` | Banco (com aviso dos formatos testados), tipo, apelido; ao lado, tabela de leitura por banco | Salvar; cancelar; excluir (modal) |

O cadastro de conta **não** fica na tela de importação; lá só se escolhe a conta, com a dica "cadastre em Contas bancárias, no menu".

---

## J29 — Importar extrato, fatura ou planilha

**Selo:** pronto (API e telas). Regras: `docs/regras_negocio.md` §13.2 a §13.4. A revisão é `/importar/revisar/:id`.

### `/importar`

Etapas 1 Enviar · 2 Revisar e corrigir · 3 Confirmar. Tipo (extrato da conta / fatura do cartão / planilha do Excel); conta ou cartão (não na planilha); aviso de formatos por banco; período (mês inteiro com seletor de mês, ou datas exatas de/até; na planilha também "Todas as datas", o padrão); área de arrastar o arquivo; "Ler extrato e revisar". Ao lado, como funciona. Abaixo, importações anteriores.

### `/importar/revisar`

- Totais: selecionados, despesas (a sua parte), entradas, a receber de amigos.
- **Tudo já vem marcado**; "Desmarcar todos" / "Marcar todos".
- Tabela: caixa, data, descrição (com etiqueta do compartilhamento), valor (e sua parte), vai virar, categoria, situação (Novo, Já lançado · concilia, Paga a fatura, Vai para a carteira, Estorno, Fora da importação), Corrigir.
- **Corrigir abre modal**: data, valor, descrição, vai virar, categoria e o bloco de despesa compartilhada (igual ao J27; na fatura, com "Compra do amigo").
- Confirmar mostra quantos entraram e, se houver compartilhadas, que foram enviadas para reconhecer.
- Planilha, antes de ler: depois de escolher o arquivo aparece a prévia — quantos lançamentos saem e os primeiros. Se a planilha não for reconhecida, abre "Ajustar colunas" com um palpite: abas para ler, começo da aba de exemplo (linhas numeradas, colunas em letra, cabeçalho destacado) e, por bloco, linha do cabeçalho, coluna da descrição, o que é cada linha (tudo despesa, tudo renda, pelo sinal, coluna de tipo, colunas de entrada e saída), coluna do valor, de onde vem a data (coluna, mês da aba, mês fixo), colunas opcionais (categoria, forma, parcela), onde parar e se vem marcado. "Ver resultado" mostra o que sai. "Salvar como modelo" guarda o ajuste; no próximo arquivo com o mesmo cabeçalho o modelo é usado sozinho ("Não usar o modelo" volta à leitura automática). Os modelos aparecem ao lado, com "Excluir". Há uma planilha de exemplo para baixar.
- Planilha: "vai virar" entre despesa à vista, despesa no vale, renda extra, renda no vale e não importar. Categoria da planilha que ainda não existe aparece como "Nova: X" e é criada ao confirmar; dá para trocar por uma existente.

---

## J30 — Dados da conta e foto

**Selo:** pronto (API e telas). Contrato: `docs/api_rest.md` § Autenticação e conta.

### Tela `/conta`

- Nome e e-mail editáveis; foto de perfil (enviar/trocar/remover). `PATCH /auth/usuario/` (multipart), parcial — manda só o que mudou.
- E-mail duplicado (de outra conta) volta erro de validação no campo.
- Sem foto: iniciais do nome, como já era no avatar do topo.

---

## J31 — Notificações

**Selo:** pronto (API e telas). Contrato: `docs/api_rest.md` § Notificações.

### Sino no topo (ao lado do avatar)

- Badge com a quantidade não lida (`GET /notificacoes/`); abre um dropdown com as últimas, mais nova primeiro.
- Clicar numa notificação marca como lida (`POST /notificacoes/{id}/ler/`) e navega para a `rota` dela, quando houver.
- "Marcar todas como lidas" (`POST /notificacoes/ler-todas/`).

### Gatilhos reais (nada de notificação de mentira)

- Convite de amizade recebido (J26); convite aceito/recusado, para quem convidou.
- Despesa compartilhada com você (J27); e, para quem lançou, quando o amigo reconhece ou não reconhece.

## Ajustes de uso (vale, dinheiro de antes, categorias padrão)

- **Vale alimentação/refeição:** renda com "É vale alimentação ou refeição" e despesa com forma "No vale" vão para um saldo separado. Rendas, Despesas e o Início mostram "No vale: gasto X de Y · sobra Z". A reserva de emergência conta as fixas no vale.
- **Dinheiro de antes do app:** ao criar objetivo ou reserva, "Já tenho guardado (R$)"; no detalhe do objetivo, "Já estava guardado antes" ao guardar. Não sai do saldo do mês e aparece no histórico como "já guardado antes".
- **Categorias padrão:** toda conta nasce com 12 categorias comuns, editáveis.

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
