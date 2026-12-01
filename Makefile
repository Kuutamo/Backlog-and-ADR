.PHONY: install dev db migrate api web types check check-python check-frontend check-types test smoke \
	prod prod-down prod-logs backup restore export-adrs prod-smoke

PROD := docker compose -f compose.prod.yml
GENERATED_TYPES := frontend/openapi.json frontend/src/api/schema.d.ts

install: ## Asenna kaikki riippuvuudet
	uv sync --locked --all-packages
	cd frontend && npm ci

db: ## Käynnistä PostgreSQL taustalle
	docker compose up -d --wait db

migrate: db ## Aja tietokantamigraatiot
	uv run alembic -c backend/alembic.ini upgrade head

api: ## Käynnistä backend (http://localhost:8000, dokumentaatio /docs)
	uv run uvicorn api.main:app --reload

web: ## Käynnistä frontend (http://localhost:5173)
	cd frontend && npm run dev

dev: migrate ## Käynnistä tietokanta, backend ja frontend
	$(MAKE) -j2 api web

types: ## Generoi frontendin tyypit backendin OpenAPI-kuvauksesta (T-02)
	uv run python -m api.openapi_export frontend/openapi.json
	cd frontend && npm run generate:types

check: check-python check-frontend check-types ## Aja samat tarkistukset kuin CI

check-python:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy
	uv run lint-imports
	uv run pytest

check-frontend:
	cd frontend && npm run lint && npm run format:check && npm run typecheck && npm test && npm run build

check-types: types ## Tarkista, että generoidut tyypit vastaavat backendin rajapintaa
	@git diff --exit-code -- $(GENERATED_TYPES) || { \
		echo "Generoidut tyypit eivät vastaa backendin rajapintaa. Aja 'make types' ja commitoi muutokset."; \
		exit 1; }

test: ## Aja vain testit
	uv run pytest
	cd frontend && npm test

smoke: ## Käynnistä koko sovellus ja tarkista, että se vastaa (sama kuin CI:n savutesti)
	cd frontend && npm run build
	scripts/smoke-test.sh

# --- Tuotantoajo omalla koneella (ADR-009) -------------------------------------

prod: ## Buildaa ja käynnistä tuotantoajo (http://127.0.0.1:8080), asetukset .env-tiedostosta
	@test -f .env || { echo "Luo ensin .env: cp .env.example .env ja vaihda salasana."; exit 1; }
	$(PROD) up -d --build --wait

prod-down: ## Pysäytä tuotantoajo (tietokanta ja kopiot säilyvät)
	$(PROD) down

prod-logs: ## Näytä tuotantoajon lokit
	$(PROD) logs -f

backup: ## Ota varmuuskopio heti (kansioon backups/)
	$(PROD) exec -T backup /scripts/backup.sh

restore: ## Palauta varmuuskopio: make restore FILE=backlog-YYYYMMDDTHHMMSSZ.dump
	@test -n "$(FILE)" || { echo "Anna kopio: make restore FILE=backlog-....dump"; exit 1; }
	$(PROD) stop app
	$(PROD) exec -T backup /scripts/restore.sh "$(FILE)"
	$(PROD) up -d --wait app

export-adrs: ## Vie ADR:t Markdowniksi kansioon adr-vienti/ (A-05)
	uv run export-adrs --url http://127.0.0.1:$${APP_PORT:-8080}/api --out adr-vienti

prod-smoke: ## Käynnistä tuotantopino tyhjästä ja testaa kopio, palautus ja vienti
	scripts/prod-smoke.sh
