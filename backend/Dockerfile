# Backendin konttikuva (D-02, ADR-011). Build-konteksti on repon juuri, koska uv.lock ja
# workspace-määrittely ovat siellä: docker build -f backend/Dockerfile .
#
# Asetukset tulevat ympäristömuuttujista: DATABASE_URL (pakollinen) ja PORT (oletus 8000).
# Migraatiot ajetaan samalla kuvalla: alembic -c /app/alembic.ini upgrade head

# --- Build: riippuvuudet ja sovellus virtuaaliympäristöön lukitiedoston mukaan -------------
FROM python:3.15-slim AS build

COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv

WORKDIR /src

# Ensin vain riippuvuudet, jotta kerros säilyy välimuistissa, kun pelkkä koodi muuttuu.
COPY pyproject.toml uv.lock ./
COPY backend/pyproject.toml backend/pyproject.toml
COPY scripts/pyproject.toml scripts/pyproject.toml
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --package api --no-install-workspace

# Sitten sovellus itse, asennettuna pakettina (ei lähdekoodia ajoaikaiseen kuvaan).
COPY backend/src backend/src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --package api --no-editable

# --- Ajo: vain virtuaaliympäristö ja migraatiot, ei build-työkaluja eikä root-käyttäjää -----
FROM python:3.15-slim AS runtime

RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY backend/alembic.ini /app/alembic.ini
COPY backend/migrations /app/migrations

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

USER 10001:10001
EXPOSE 8000

# exec: uvicorn saa SIGTERMin suoraan ja sammuu hallitusti. Proxy-otsakkeisiin luotetaan,
# koska serverless-alustoilla liikenne tulee aina alustan kuormantasaajan kautta.
CMD ["sh", "-c", "exec uvicorn api.main:app --host 0.0.0.0 --port \"$PORT\" --proxy-headers --forwarded-allow-ips='*'"]
