# Frontend (Angular) — contrato com este backend

O app web vive em **outro repositório**. Este arquivo é o acordo: stack, pastas, visual e o que o front **não** pode fazer.

Alvo: **Angular 22** (estável em 2026-09: 22.1.x), TypeScript, standalone + signals, deploy na **Vercel** (`docs/hospedagem.md`).

## O que o front pode e não pode

Pode: telas, rotas, formulários, chamar `/api/v1/`, formatar dinheiro para exibir.

Não pode: calcular saldo, reserva, parcela, aporte, **partes de despesa compartilhada, fatura ou carteira**; enviar `usuario_id`; guardar senha ou secret; inventar endpoint. Demonstrativo de investimentos vem pronto da API (`GET /investimentos/demonstrativo/`).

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
├── styles.css              # Tailwind + preset Spartan; importa os tokens
├── estilos/
│   └── tokens.css          # única fonte de cor/fonte/espaço
└── app/
    ├── app.ts
    ├── app.routes.ts
    ├── nucleo/             # interceptor JWT, auth guard, http
    ├── compartilhado/      # pipe dinheiro, layout, ui/ (Helm do Spartan)
    └── funcionalidades/
        ├── autenticacao/
        ├── financeiro/     # despesas, rendas, categorias
        ├── cartoes/
        ├── inicio/         # painel personalizável (J21)
        ├── objetivos/      # objetivos, reserva, simulador, guardar todo mês
        ├── investimentos/  # carteira / demonstrativo (Fase 4)
        ├── amigos/         # amigos, pedidos, acertos (J26, J27)
        ├── contas/         # contas bancárias (J28)
        └── importacao/     # importar extrato e fatura (J29)
```

Uma pasta de funcionalidade = uma fatia do `docs/arquitetura.md`. Sem “god module”. Componentes standalone; estado com signals; HTTP em serviços por funcionalidade (`despesa.service.ts`), nunca na tela.

Rotas em português: `/entrar`, `/cadastro`, `/recuperar`, `/inicio`, `/despesas`, `/rendas`, `/categorias`, `/conta`, `/conta/aparencia`, `/cartoes`, `/contas`, `/amigos`, `/objetivos`, `/investimentos`, `/importar`. Mapa completo (o que cada tela chama, campos, estados): `docs/jornadas.md`.

## Design system (tokens)

Fonte da verdade: `src/estilos/tokens.css` **no repositório do frontend**. Este doc não repete valores, para não ficar desatualizado.

- Paleta azul em `oklch`, nos nomes do Spartan (`--primary`, `--background`…) e nos aliases `--apprumo-*`.
- Uma família de fonte: **DM Sans**, com números tabulares em dinheiro (classe `apprumo-dinheiro`).
- Escala de espaço de 4px (`--apprumo-espaco-1` … `--apprumo-espaco-8`), um raio (`--apprumo-raio`) e uma sombra suave.
- Nenhum componente usa hex ou fonte soltos: só `var(--apprumo-*)` ou classes semânticas do Tailwind (`bg-primary`, `text-muted-foreground`).
- Sem gradiente (exceto o preenchimento dos gráficos de pizza/rosca). Modo escuro, paletas e paleta personalizada só pela J22 (`docs/jornadas.md`; regras em `docs/regras_negocio.md` §14). Sucesso, perigo e aviso não mudam com o tema.
- Paleta: cada tema define `--primary` e os tons derivados, e **7 cores de gráfico** (`--chart-1` a `--chart-7`). Menu ativo, botões, etiquetas, cabeçalho de tabela, barras de progresso e todos os gráficos usam esses tokens, para a paleta valer no app inteiro.
- Etiquetas: situação na coluna própria é pílula; observação abaixo de uma descrição usa cantos arredondados não circulares (raio pequeno).
- Ações são botões (inclusive "Voltar"); linha de tabela clicável tem hover. Referência visual: protótipo "Apprumo — apresentação do produto" (https://claude.ai/artifact/2ePHjuC2MBYcfvTJvSRGZy).

### Componentes

**Spartan** (`@spartan-ng`): Helm (componentes copiados pela CLI em `compartilhado/ui/`) + Brain (primitivos) + Tailwind, tematizado pelos tokens. Não usar Angular Material nem misturar outro kit (Bootstrap, ng-bootstrap, PrimeNG).

## Harness de IA (no repo do front)

Mesmos slash commands (`/nova-feature`, …). Rules próprias: idioma, tokens, “não calcular saldo”, interceptor JWT, rotas pt-BR. Sem copiar `guarda-calculo-financeiro` nem queryset Django.

## Idioma

pt-BR em template, classes, rotas, testes (`despesa-lista.spec.ts`), mensagens. APIs do Angular (`inject`, `signal`) ficam em inglês.

## Auth e HTTP

- `Authorization: Bearer <access>` via interceptor.
- 401 → renovar ou ir para `/entrar`. Corpo de erro: `mensagem` (não `detail`). Nunca `usuario_id` no JSON.
- Base URL: env `apiUrl` (local `http://localhost:8000/api/v1`, produção URL da API, não da Vercel).
