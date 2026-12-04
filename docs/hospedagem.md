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

## Custo zero (fase atual: uso pessoal, ~5 usuários)

Conferido em dez/2026. Planos grátis mudam: revisar antes do deploy.

| Peça | Onde (grátis) | Atenção |
|---|---|---|
| Angular | Vercel Hobby | Só uso pessoal, não comercial. Se virar negócio: Vercel Pro |
| PostgreSQL | Neon Free | 1 GB por projeto. Repousa após 5 min ocioso e acorda na próxima consulta (essa primeira fica mais lenta) |
| API Django | Render Free (web service) | Dorme após 15 min sem tráfego e leva ~1 min para acordar. O primeiro acesso depois de um tempo parado é lento |
| Celery worker / Beat | **Render não tem worker nem cron job grátis** | Ver abaixo |
| Redis | Nenhum enquanto não houver worker (Upstash free se precisar) | |

Descartados nesta fase: Supabase Free (pausa o projeto após 1 semana sem uso, ruim para app pessoal usado de vez em quando), Postgres grátis do Render (expira em 30 dias), Fly.io (sem plano grátis para conta nova).

### Celery sem custo

Enquanto estiver no grátis:

- tarefas assíncronas rodam de forma síncrona, na própria requisição (`CELERY_TASK_ALWAYS_EAGER` ligado por variável de ambiente). Com ~5 usuários o volume é mínimo;
- tarefas periódicas (o que seria o Beat) viram management command (`python manage.py <tarefa>`), executado por agendador externo grátis: workflow agendado do GitHub Actions, com `DATABASE_URL` em secret do repositório.

O código continua escrito como task Celery. Para escalar: ligar worker + Beat + Redis (plano pago) e desligar o modo síncrono. Nenhuma regra de negócio muda. Implementar só via PLAN (mexe em `config/settings.py`).

### Variáveis obrigatórias em produção

- `DJANGO_DEBUG=false` (já é o padrão).
- `DJANGO_SECRET_KEY` forte (50+ caracteres aleatórios). Sem ela a API **não sobe**.
- `DRF_NUM_PROXIES=1` no Render/Railway, para o limite de tentativas ver o IP real do usuário.
- `WEB_CONCURRENCY=1` enquanto o cache for em memória (limites de tentativa contados num processo só).

### Backup

O plano grátis não garante recuperação. `pg_dump` agendado (GitHub Actions) para um armazenamento próprio.

### Quando sair do grátis

API sem cold start: instância paga do Render (ou Railway). Banco: Neon Launch (paga por uso, sem mínimo mensal). Como tudo é Postgres via `DATABASE_URL` e API sem estado, a troca é de configuração, não de código.

## O que a IA não deve fazer

- Gerar deploy Django na Vercel (`vercel.json` de Python serverless, adapters WSGI para Vercel). O `vercel.json` de **static/SPA Angular** pertence ao repo do frontend.
- Assumir SQLite em produção.
- Hardcodar host de banco; só `DATABASE_URL`.
