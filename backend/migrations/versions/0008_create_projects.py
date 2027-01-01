"""Luo projektit ja oletusprojektin Backlog-and-ADR (P-01, ADR-017)

Revision ID: 0008
Revises: 0007
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Kirjoitettu tähän eikä tuotu mallista, jotta migraatio ei muutu mallin mukana.
DEFAULT_PROJECT_ID = "00000000-0000-4000-8000-000000000001"
KEY_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*$"


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("key", sa.String(length=50), nullable=False, unique=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.clock_timestamp(),
        ),
        sa.CheckConstraint(f"key ~ '{KEY_PATTERN}'", name="ck_projects_key"),
    )
    # Aiemmat tarinat ja ADR:t siirretään tähän projektiin tarinassa P-02.
    op.execute(
        sa.text(
            "INSERT INTO projects (id, key, name) "
            "VALUES (CAST(:id AS uuid), 'backlog-and-adr', 'Backlog-and-ADR')"
        ).bindparams(id=DEFAULT_PROJECT_ID)
    )


def downgrade() -> None:
    op.drop_table("projects")
