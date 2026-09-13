# khamar_tag — developer entry points.
# Everything assumes you are in the repository root.

SHELL := /bin/bash
API   := apps/api
WEB   := apps/web
VENV  := $(API)/.venv
PY    := $(VENV)/bin/python
PIP   := $(VENV)/bin/pip
PYTHON ?= python3.12

.PHONY: help install install-api install-web dev dev-db dev-api dev-web \
        migrate migration seed test test-api lint lint-api lint-web types \
        build clean down

help:
	@echo "make install   install python venv + pnpm workspace"
	@echo "make dev       postgres, then api (:8000) and web (:3000) together"
	@echo "make migrate   apply alembic migrations"
	@echo "make seed      load the six demo animals into the database"
	@echo "make test      pytest"
	@echo "make lint      ruff + tsc"
	@echo "make types     regenerate web/src/types/api.ts from the OpenAPI schema"
	@echo "make down      stop the docker services"

install: install-api install-web

install-api:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r $(API)/requirements-dev.txt
	@test -f $(API)/.env || cp $(API)/.env.example $(API)/.env
	@echo "api ready — $(VENV)"

install-web:
	pnpm install
	@test -f $(WEB)/.env.local || cp $(WEB)/.env.local.example $(WEB)/.env.local
	@echo "web ready"

dev-db:
	docker compose -f infra/docker-compose.yml up -d postgres
	@bash scripts/wait-for-db.sh

dev: dev-db
	@bash scripts/dev.sh

dev-api:
	cd $(API) && .venv/bin/uvicorn app.main:app --reload --port 8000

dev-web:
	pnpm --filter @khamar/web dev

migrate:
	cd $(API) && .venv/bin/alembic upgrade head

# make migration m="add sales table"
migration:
	cd $(API) && .venv/bin/alembic revision -m "$(m)"

seed:
	@bash scripts/seed.sh

test: test-api

test-api:
	cd $(API) && .venv/bin/pytest

lint: lint-api lint-web

lint-api:
	cd $(API) && .venv/bin/ruff check . && .venv/bin/ruff format --check .

lint-web:
	pnpm --filter @khamar/web typecheck
	pnpm --filter @khamar/web lint

types:
	@bash scripts/gen-types.sh

build:
	pnpm --filter @khamar/web build

down:
	docker compose -f infra/docker-compose.yml down

clean: down
	rm -rf $(VENV) node_modules $(WEB)/node_modules $(WEB)/.next
