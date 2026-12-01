"""Sovelluksen asetukset ympäristömuuttujista."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Asetukset. Oletukset vastaavat docker-compose.yml:n kehitystietokantaa."""

    database_url: str = "postgresql+psycopg://backlog:backlog@localhost:5432/backlog"
    # Buildatun frontendin kansio tuotantoajossa (api.serve). Kehityksessä tyhjä.
    static_dir: Path | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
