"""Tuotantoajon sovellus (ADR-009).

Yksi prosessi tarjoilee buildatun frontendin juuresta ja rajapinnan polusta ``/api``,
samoin kuin kehityspalvelin ohjaa ``/api``-kutsut backendille. Rajapinnan polut eivät
muutu, joten kehitys, testit ja generoidut tyypit (ADR-008) käyttävät edelleen
``api.main:app``ia.

Käynnistys: ``uvicorn api.serve:app``. Frontendin kansio annetaan ympäristömuuttujalla
``STATIC_DIR``.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from api.config import get_settings
from api.main import app as api_app


def create_app(static_dir: Path | None) -> FastAPI:
    """Kokoaa rajapinnan ja (jos annettu) frontendin samaan sovellukseen."""
    root = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    root.mount("/api", api_app)
    if static_dir is not None:
        root.mount("/", StaticFiles(directory=static_dir, html=True), name="frontend")
    return root


app = create_app(get_settings().static_dir)
