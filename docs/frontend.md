# Frontend (Angular) — contrato com este backend

O app web vive em **outro repositório**. Este arquivo é o acordo: stack, pastas, visual e o que o front **não** pode fazer.

Alvo: **Angular 22** (estável em 2026-09: 22.1.x), TypeScript, standalone + signals, deploy na **Vercel** (`docs/hospedagem.md`).

## O que o front pode e não pode

Pode: telas, rotas, formulários, chamar `/api/v1/`, formatar dinheiro para exibir.

Não pode: calcular saldo, reserva, parcela, aporte **ou carteira**; enviar `usuario_id`; guardar senha ou secret; inventar endpoint. Demonstrativo de investimentos vem pronto da API (`GET /investimentos/demonstrativo/`).

Formatação (só apresentação):

```ts
new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(valor);
```

Valores monetários da API chegam como string decimal (`"10.50"`). Não usar `number` do JS para somar dinheiro.

## Organização (espelha os apps Django)

Pastas e arquivos em **pt-BR** (kebab-case). Exceções só da CLI Angular (`app.config.ts`, `main.ts`).

```text
src/
├── index.html
├── styles.css              # importa tokens + reset
├── estilos/
│   ├── tokens.css          # única fonte de cor/fonte/espaço
│   └── tema-material.css   # mapeia tokens → Angular Material
└── app/
    ├── app.ts
    ├── app.routes.ts
    ├── nucleo/             # interceptor JWT, auth guard, http
    ├── compartilhado/      # pipe dinheiro, botão, layout
    └── funcionalidades/
        ├── autenticacao/
        ├── financeiro/     # despesas, rendas, categorias
        ├── cartoes/
        ├── objetivos/
        ├── reservas/
        └── investimentos/  # carteira / demonstrativo (Fase 4)
```

Uma pasta de funcionalidade = uma fatia do `docs/arquitetura.md`. Sem “god module”. Componentes standalone; estado com signals; HTTP em serviços por funcionalidade (`despesa.service.ts`), nunca na tela.

Rotas em português: `/entrar`, `/cadastro`, `/recuperar`, `/inicio`, `/despesas`, `/rendas`, `/categorias`, `/conta`, `/cartoes`, `/objetivos`, `/investimentos` (Fase 4). Mapa completo (o que cada tela chama, campos, estados): `docs/jornadas.md`.

## Design system (tokens)

Nenhum componente usa hex/fonte soltos. Só `var(--apprumo-*)`.

Paleta pensada para finanças pessoais: leitura de números, confiança, contraste WCAG AA.

### Cor

| Token | Uso | Valor |
|---|---|---|
| `--apprumo-cor-fundo` | Página | `#F4F6F3` |
| `--apprumo-cor-superficie` | Cards, sheets | `#FFFFFF` |
| `--apprumo-cor-texto` | Título e corpo | `#1A2420` |
| `--apprumo-cor-texto-suave` | Hint, labels | `#5A6B64` |
| `--apprumo-cor-primaria` | Ação principal, nav ativa | `#1B6B4A` |
| `--apprumo-cor-primaria-hover` | Hover do primário | `#15583C` |
| `--apprumo-cor-primaria-fraca` | Chip, fundo de destaque | `#E3F2EB` |
| `--apprumo-cor-acento` | Detalhe (não para texto longo) | `#B8862A` |
| `--apprumo-cor-borda` | Divisórias | `#D7DFDA` |
| `--apprumo-cor-sucesso` | Pago, positivo | `#1B6B4A` |
| `--apprumo-cor-perigo` | Erro, despesa crítica | `#B42318` |
| `--apprumo-cor-aviso` | Pendente | `#B54708` |

Não inventar terceira cor de marca. Sem gradiente no MVP.

### Tipografia

Uma família só: **DM Sans** (Google Fonts), com números tabulares para dinheiro.

| Token | Uso | Valor |
|---|---|---|
| `--apprumo-fonte` | Tudo | `"DM Sans", "Segoe UI", sans-serif` |
| `--apprumo-fonte-tamanho-xs` | Caption | `0.75rem` |
| `--apprumo-fonte-tamanho-sm` | Label | `0.875rem` |
| `--apprumo-fonte-tamanho-md` | Corpo | `1rem` |
| `--apprumo-fonte-tamanho-lg` | Título de seção | `1.25rem` |
| `--apprumo-fonte-tamanho-xl` | Título de página | `1.75rem` |
| `--apprumo-fonte-peso-regular` | Corpo | `400` |
| `--apprumo-fonte-peso-medio` | Botão, label | `500` |
| `--apprumo-fonte-peso-forte` | Título, saldo | `700` |

Em valores monetários: `font-variant-numeric: tabular-nums`.

### Espaço, raio, sombra

Escala de 4px: `--apprumo-espaco-1` = `0.25rem` … `--apprumo-espaco-8` = `2rem`.

- Raio padrão: `--apprumo-raio` = `0.75rem` (cards e inputs).
- Sombra: uma só, suave (`0 1px 3px rgb(26 36 32 / 8%)`). Sem neon.

### Componentes

Angular Material **tematizado com estes tokens** (botão, campo, tabela, dialog). Não misturar outro kit (Bootstrap, ng-bootstrap, PrimeNG) no MVP.

## Harness de IA (no repo do front)

Mesmos slash commands (`/nova-feature`, …). Rules próprias: idioma, tokens, “não calcular saldo”, interceptor JWT, rotas pt-BR. Sem copiar `guarda-calculo-financeiro` nem queryset Django.

## Idioma

pt-BR em template, classes, rotas, testes (`despesa-lista.spec.ts`), mensagens. APIs do Angular (`inject`, `signal`) ficam em inglês.

## Auth e HTTP

- `Authorization: Bearer <access>` via interceptor.
- 401 → renovar ou ir para `/entrar`. Corpo de erro: `mensagem` (não `detail`). Nunca `usuario_id` no JSON.
- Base URL: env `apiUrl` (local `http://localhost:8000/api/v1`, produção URL da API, não da Vercel).
