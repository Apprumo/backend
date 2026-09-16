# Desenvolvimento local (sem Docker)

Postgres **na máquina** (Windows ou WSL). Produção continua só com `DATABASE_URL` de um provedor gerenciado — `docs/hospedagem.md`. Não usar Docker agora.

Os testes (`make teste`) usam SQLite em memória e **não** precisam do Postgres. `make migrate` e `make run` **sim**.

## 1. Postgres instalado e no ar

No seu WSL já há PostgreSQL 17 em `127.0.0.1:5432`. Se em outra máquina:

```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo service postgresql start   # ou: sudo systemctl start postgresql
pg_isready -h 127.0.0.1 -p 5432
```

No Windows nativo (sem WSL): [instalador EDB](https://www.postgresql.org/download/windows/) na porta 5432. O `DATABASE_URL` aponta para `localhost` do mesmo jeito.

## 2. Usuário e banco `apprumo`

No WSL, **uma vez**:

```bash
sudo -u postgres psql -f scripts/criar_banco_local.sql
```

Isso cria o papel `apprumo` / senha `apprumo` e o banco `apprumo` (iguais ao `.env.example`). Se o `sudo` pedir senha, é a do Linux.

Alternativa equivalente:

```bash
sudo -u postgres createuser --login --pwprompt apprumo
sudo -u postgres createdb -O apprumo apprumo
```

(use a mesma senha que colocar no `.env`.)

## 3. `.env`

```bash
make env
```

Confira `DATABASE_URL` (não commitar `.env`):

```text
DATABASE_URL=postgres://apprumo:apprumo@localhost:5432/apprumo
```

Se a senha do papel não for `apprumo`, troque só no `.env`. Ajuste também `DJANGO_SECRET_KEY` para 32+ caracteres.

Erro `password authentication failed for user "apprumo"`: o servidor está no ar, mas o papel/senha não batem. Refaça o passo 2 ou alinhe a URL.

## Ambiente

Não há `DJANGO_ENV`. O que existe:

- `DJANGO_DEBUG=true` — local / desenvolvimento
- `DJANGO_DEBUG=false` — produção

O e-mail **não** segue o DEBUG. Segue `EMAIL_BACKEND`.

## E-mail

Padrão no `.env.example`: `console` — o texto sai no **terminal** do `make run`, não na caixa de entrada. Esse dump é MIME quoted-printable (`=3D`); não copie o token dali.

SMTP (Gmail etc.): no `.env`, use `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` e preencha `EMAIL_HOST_*`. Com Gmail, `DEFAULT_FROM_EMAIL` deve ser o mesmo endereço autenticado. Reinicie o Django depois de alterar o `.env`. Não commitar senha.

O `.env` que você já tem **não** é sobrescrito por `make env`. Copie as chaves novas do `.env.example` à mão.

## 4. Migrar e subir a API

```bash
make requirements   # se o venv ainda não tiver as deps
make migrate
make run
```

API em `http://127.0.0.1:8000/api/v1/auth/cadastro/`. Admin: `http://127.0.0.1:8000/admin/` após `make superusuario`.

Redis/Celery **não** são obrigatórios para autenticação. Só quando houver filas (parcelas, e-mail em worker).

## 5. Quando for para `main` / produção

1. Postgres gerenciado (Neon, etc.) — `docs/hospedagem.md`.
2. No provedor da API, `DATABASE_URL` da nuvem (`sslmode=require`). **Nunca** o Postgres da sua casa.
3. `.env` local continua no gitignore. Secrets só no painel do host.
4. `make migrate` (ou o release command do host) contra o banco da nuvem.
5. `DJANGO_DEBUG=false` e `DJANGO_SECRET_KEY` forte.

Nada muda no código: sempre `DATABASE_URL`. Local = localhost; `main` = URL do provedor.
