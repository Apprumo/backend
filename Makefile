# Apprumo backend — GNU Make (WSL, Git Bash ou Linux/macOS).
# No PowerShell nativo o Make costuma não existir; use WSL: `make ajuda`

.DEFAULT_GOAL := ajuda

PYTHON ?= python3
ifeq ($(OS),Windows_NT)
  VENV_DIR := env/Scripts
  VENV_PY := env/Scripts/python.exe
else
  VENV_DIR := env/bin
  VENV_PY := env/bin/python
endif

DJANGO := $(VENV_PY) manage.py
PYTEST := $(VENV_PY) -m pytest
RUFF := $(VENV_PY) -m ruff

.PHONY: ajuda requirements instalar setup-dev env banco migrate migrations run teste lint format superusuario

ajuda:
	@echo "Alvos:"
	@echo "  make requirements   venv env/ + requirements/development.txt"
	@echo "  make banco          cria papel/banco Postgres local (sudo postgres)"
	@echo "  make env            copia .env.example se ainda nao existir .env"
	@echo "  make migrate        django migrate"
	@echo "  make migrations     django makemigrations"
	@echo "  make run            runserver 0.0.0.0:8000"
	@echo "  make teste          pytest (apps/)"
	@echo "  make lint           ruff check"
	@echo "  make format         ruff format"
	@echo "  make superusuario   createsuperuser"

# Ruff, pytest e o restante de desenvolvimento entram por development.txt.
requirements instalar setup-dev:
	$(PYTHON) -m venv env
	$(VENV_PY) -m pip install --upgrade pip
	$(VENV_PY) -m pip install -r requirements/development.txt

env:
	@test -f .env || cp .env.example .env
	@echo ".env ok (nao commitar)."

# Postgres local, sem Docker. Ver docs/desenvolvimento.md.
banco:
	sudo -u postgres psql -f scripts/criar_banco_local.sql
	@echo "Banco local ok. DATABASE_URL=postgres://apprumo:apprumo@localhost:5432/apprumo"

migrate:
	$(DJANGO) migrate

migrations:
	$(DJANGO) makemigrations

run:
	$(DJANGO) runserver 0.0.0.0:8000

teste:
	$(PYTEST)

lint:
	$(RUFF) check .

format:
	$(RUFF) format .

superusuario:
	$(DJANGO) createsuperuser
