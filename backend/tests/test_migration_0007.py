"""Migraatio 0007 lisää tarinoille WSJF-pisteet (B-06)."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"
TRUNCATE = text("TRUNCATE TABLE acceptance_criteria, stories, adrs")
# Edellinen sovellusversio ei anna pisteitä. Tallennuksen on toimittava silti, jotta automaattinen
# palautus edelliseen versioon toimii uuden skeeman kanssa (ADR-013).
INSERT_WITHOUT_SCORES = "INSERT INTO stories (id, title) VALUES (gen_random_uuid(), :title)"


def test_existing_and_old_version_rows_stay_unscored(engine: Engine, database_url: str) -> None:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    with engine.begin() as connection:
        connection.execute(TRUNCATE)
    command.downgrade(config, "0006")
    try:
        with engine.begin() as connection:
            connection.execute(text(INSERT_WITHOUT_SCORES), {"title": "Vanha"})
    finally:
        command.upgrade(config, "head")

    with engine.begin() as connection:
        connection.execute(text(INSERT_WITHOUT_SCORES), {"title": "Vanhan version tallennus"})
        rows = connection.execute(
            text("SELECT business_value, time_criticality, risk_reduction, job_size FROM stories")
        ).all()
        connection.execute(TRUNCATE)

    assert [tuple(row) for row in rows] == [(None, None, None, None)] * 2


@pytest.mark.parametrize(
    "column", ["business_value", "time_criticality", "risk_reduction", "job_size"]
)
def test_database_rejects_value_outside_scale(engine: Engine, column: str) -> None:
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(
            text(f"INSERT INTO stories (id, title, {column}) VALUES (gen_random_uuid(), 'T', 4)")
        )
