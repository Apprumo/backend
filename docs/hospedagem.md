# Hospedagem

## Papéis

| Peça | Onde | Por quê |
|---|---|---|
| Frontend Angular 22 | **Vercel** | SPA gerada por `ng build` (`docs/frontend.md`) |
| API Django + Celery + Redis | **Não na Vercel** — Railway, Render, Fly.io ou Cloud Run | Precisa de processo longo (WSGI/ASGI + worker Beat) |
| PostgreSQL | **Provedor gerenciado**, separado do app | A Vercel não hospeda este banco; a API só recebe `DATABASE_URL` |

A Vercel é serverless: timeout curto, sem worker Celery, disco efêmero. Este backend (parcelas, recálculo, Beat) não deve ir para lá.

## PostgreSQL

Único banco do projeto. Sempre via `DATABASE_URL` (já no `.env.example`).

Opções compatíveis com frontend na Vercel (escolha na hora do deploy; não travar agora):

1. **Neon** — Postgres gerenciado, encaixa bem com Vercel (pooler, SSL). Preferência inicial.
2. **Supabase** — Postgres + extras; usar só o banco se não precisarmos do resto.
3. **Railway / Render Postgres** — simples se a API já estiver no mesmo provedor.

Local **sem Docker**: Postgres instalado na máquina — `docs/desenvolvimento.md`.
Produção: provedor gerenciado (Neon sugerido) — este doc.

Regras:

- SSL em produção (`sslmode=require` ou URL do provedor).
- Não commitar host/senha. Copiar `.env.example` → `.env`.
- Driver: `psycopg` v3 (`psycopg[binary]`).

## Redis / Celery

No mesmo serviço da API (Redis do Railway/Render) **ou** Upstash Redis, se quiser Redis “serverless”. Beat e worker sobem **junto da API**, não na Vercel.

## CORS

Quando o Angular existir na Vercel, liberar a origem em `CORS_ALLOWED_ORIGINS` (`.env.example`). Não usar `CORS_ALLOW_ALL_ORIGINS` em produção.

## O que a IA não deve fazer

- Gerar deploy Django na Vercel (`vercel.json` de Python serverless, adapters WSGI para Vercel). O `vercel.json` de **static/SPA Angular** pertence ao repo do frontend.
- Assumir SQLite em produção.
- Hardcodar host de banco; só `DATABASE_URL`.
