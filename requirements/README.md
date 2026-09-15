# Dependências Python — Apprumo backend

Python **3.12+** (alvo **3.13**, ver `.python-version`). Pins conferidos no PyPI em 2026-09-15.

```bash
make requirements
make env
```

Sem Make (PowerShell nativo):

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Unix:    source .venv/bin/activate
pip install -r requirements/development.txt
```

Alvos: `make ajuda` (`servidor`, `teste`, `migrar`, `lint`, …). GNU Make no WSL ou Git Bash.

Produção: `pip install -r requirements/production.txt`

Não commitar `.venv` nem `.env`. Copie `.env.example`.

Banco em desenvolvimento: Postgres **local, sem Docker** — `docs/desenvolvimento.md` (`make banco`, `make migrate`).
Produção: `DATABASE_URL` de provedor gerenciado — `docs/hospedagem.md`.
Testes (`make teste`) usam SQLite em memória e não precisam do Postgres.
Agendamentos Celery: `beat_schedule` na config. `django-celery-beat` ainda não declara suporte a Django 6.1.
Cliente Redis pinado em **6.4.0**: Celery/Kombu 5.6 ainda exige `redis<6.5` (a 8.1.0 do PyPI conflita).
