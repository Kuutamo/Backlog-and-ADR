"""Migraatio 0006 antaa olemassa oleville ADR:ille tyhjän tagilistan (A-04)."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"
# Edellinen sovellusversio ei anna tageja. Tallennuksen on toimittava silti, jotta automaattinen
# palautus edelliseen versioon toimii uuden skeeman kanssa (ADR-013).
INSERT_WITHOUT_TAGS = (
    "INSERT INTO adrs (id, number, title, context, decision) "
    "VALUES (gen_random_uuid(), :number, 'Vanha', 'K', 'P')"
)


def test_existing_and_old_version_rows_get_empty_tags(engine: Engine, database_url: str) -> None:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE TABLE acceptance_criteria, stories, adrs"))
    command.downgrade(config, "0005")
    try:
        with engine.begin() as connection:
            connection.execute(text(INSERT_WITHOUT_TAGS), {"number": 1})
    finally:
        command.upgrade(config, "head")

    with engine.begin() as connection:
        connection.execute(text(INSERT_WITHOUT_TAGS), {"number": 2})
        tags = connection.scalars(text("SELECT tags FROM adrs ORDER BY number")).all()
        connection.execute(text("TRUNCATE TABLE acceptance_criteria, stories, adrs"))

    assert tags == [[], []]
