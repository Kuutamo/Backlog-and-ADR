.PHONY: install dev db migrate api web types export-adrs check check-python check-frontend check-types test smoke smoke-images up down

GENERATED_TYPES := frontend/openapi.json frontend/src/api/model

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

up: ## Käynnistä koko sovellus konttikuvista taustalle, tuotannon kaltaisesti (http://localhost:8080)
	docker compose --profile app up --build --wait
	@echo "Sovellus käynnissä konteista: http://localhost:8080 (backend http://localhost:8000/docs)"

down: ## Pysäytä konteista käynnistetty sovellus (tietokannan data säilyy)
	docker compose --profile app down

types: ## Generoi frontendin tyypit backendin OpenAPI-kuvauksesta (T-02)
	uv run python -m api.openapi_export frontend/openapi.json
	cd frontend && npm run generate:types

export-adrs: ## Vie projektin ADR:t Markdown-tiedostoiksi kansioon adr-vienti (A-05, vaatii käynnissä olevan backendin)
	uv run export-adrs --url $(or $(URL),http://localhost:8000) --project $(or $(PROJECT),backlog-and-adr) --out $(or $(OUT),adr-vienti)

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
	@git diff --exit-code -- $(GENERATED_TYPES) \
		&& test -z "$$(git ls-files --others --exclude-standard -- $(GENERATED_TYPES))" || { \
		git ls-files --others --exclude-standard -- $(GENERATED_TYPES); \
		echo "Generoidut tyypit eivät vastaa backendin rajapintaa. Aja 'make types' ja commitoi muutokset."; \
		exit 1; }

test: ## Aja vain testit
	uv run pytest
	cd frontend && npm test

smoke: ## Käynnistä koko sovellus ja tarkista, että se vastaa (sama kuin CI:n savutesti)
	cd frontend && npm run build
	scripts/smoke-test.sh

smoke-images: ## Buildaa konttikuvat ja tarkista, että sovellus toimii niistä (D-02, ADR-011)
	scripts/smoke-test-images.sh
