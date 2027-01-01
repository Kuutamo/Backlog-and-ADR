"""Alembicin ajoympäristö."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine

import api.adr.models  # noqa: F401  (rekisteröi mallit Base.metadataan)
import api.backlog.models  # noqa: F401
from api.config import get_settings
from api.db import Base
from api.projects.models import Project

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

# Mallit rekisteröityvät Base.metadataan, kun ne importataan.
REGISTERED_MODELS = (Project,)
target_metadata = Base.metadata


def database_url() -> str:
    return config.get_main_option("sqlalchemy.url") or get_settings().database_url


def run_migrations_offline() -> None:
    context.configure(url=database_url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(database_url())
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
