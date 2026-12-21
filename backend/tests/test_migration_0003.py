"""Migraatio 0003 antaa olemassa oleville riveille tilan (B-02, A-02)."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def test_existing_rows_get_initial_status(engine: Engine, database_url: str) -> None:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE TABLE acceptance_criteria, stories, adrs"))
    command.downgrade(config, "0002")
    try:
        with engine.begin() as connection:
            connection.execute(
                text("INSERT INTO stories (id, title) VALUES (gen_random_uuid(), 'Vanha')")
            )
            connection.execute(
                text(
                    "INSERT INTO adrs (id, number, title, context, decision) "
                    "VALUES (gen_random_uuid(), 1, 'Vanha', 'K', 'P')"
                )
            )
    finally:
        command.upgrade(config, "head")

    with engine.begin() as connection:
        story_status = connection.scalar(text("SELECT status FROM stories"))
        adr = connection.execute(
            text("SELECT status, status_changed_at = created_at, superseded_by FROM adrs")
        ).one()
        connection.execute(text("TRUNCATE TABLE acceptance_criteria, stories, adrs"))

    assert story_status == "backlog"
    assert tuple(adr) == ("proposed", True, None)
