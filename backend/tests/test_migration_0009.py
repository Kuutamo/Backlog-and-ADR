"""Migraatio 0009 liittää tarinat ja ADR:t projekteihin (P-02, ADR-017)."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"
DEFAULT_PROJECT_ID = "00000000-0000-4000-8000-000000000001"
TRUNCATE = text("TRUNCATE TABLE acceptance_criteria, stories, adrs")
# Edellinen sovellusversio ei tunne projekteja. Sen tallennusten on toimittava uuden skeeman kanssa,
# jotta automaattinen palautus edelliseen versioon toimii (ADR-013).
INSERT_STORY = text("INSERT INTO stories (id, title) VALUES (gen_random_uuid(), :title)")
INSERT_ADR = text(
    "INSERT INTO adrs (id, number, title, context, decision) "
    "VALUES (gen_random_uuid(), :number, 'Vanha', 'K', 'P')"
)


def test_existing_and_old_version_rows_belong_to_default_project(
    engine: Engine, database_url: str
) -> None:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    with engine.begin() as connection:
        connection.execute(TRUNCATE)
    command.downgrade(config, "0008")
    try:
        with engine.begin() as connection:
            connection.execute(INSERT_STORY, {"title": "Ennen"})
            connection.execute(INSERT_ADR, {"number": 1})
    finally:
        command.upgrade(config, "head")

    with engine.begin() as connection:
        connection.execute(INSERT_STORY, {"title": "Vanhan version tallennus"})
        connection.execute(INSERT_ADR, {"number": 2})
        story_projects = connection.scalars(text("SELECT project_id::text FROM stories")).all()
        adr_projects = connection.scalars(text("SELECT project_id::text FROM adrs")).all()
        connection.execute(TRUNCATE)

    assert story_projects == [DEFAULT_PROJECT_ID] * 2
    assert adr_projects == [DEFAULT_PROJECT_ID] * 2
