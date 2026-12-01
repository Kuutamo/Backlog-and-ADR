# Tuotantoajon kuva (ADR-009): frontend buildataan Nodella, ja FastAPI tarjoilee sen
# yhdessä rajapinnan kanssa. Riippuvuudet asennetaan lukitustiedostoista.

# --- 1. Frontend -------------------------------------------------------------
FROM node:22-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- 2. Backend --------------------------------------------------------------
FROM python:3.12-slim AS app
RUN pip install --no-cache-dir uv==0.11.32

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUNBUFFERED=1
WORKDIR /app

# Ensin pelkät riippuvuudet, jotta kerros säilyy välimuistissa koodimuutoksissa.
COPY pyproject.toml uv.lock ./
COPY backend/pyproject.toml backend/
COPY scripts/pyproject.toml scripts/
RUN uv sync --locked --no-dev --package api --no-install-workspace

COPY backend/ backend/
RUN uv sync --locked --no-dev --package api --no-editable

COPY --from=frontend /app/frontend/dist /app/static

RUN useradd --system --uid 10001 app
USER app

ENV PATH="/app/.venv/bin:$PATH" \
    STATIC_DIR=/app/static
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=5 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health', timeout=2)"]

# Migraatiot ajetaan ennen käynnistystä, joten uusi versio päivittää skeeman itse.
CMD ["sh", "-c", "alembic -c backend/alembic.ini upgrade head && exec uvicorn api.serve:app --host 0.0.0.0 --port 8000 --proxy-headers"]
