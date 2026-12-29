"""Lisää ADR:ille tagit (A-04, ADR-015)

Revision ID: 0006
Revises: 0005
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Oletusarvo pitää edellisen sovellusversion tallennukset toimivina, jos julkaisu palautetaan
    # (ADR-013).
    op.add_column(
        "adrs",
        sa.Column("tags", postgresql.ARRAY(sa.Text()), nullable=False, server_default="{}"),
    )


def downgrade() -> None:
    op.drop_column("adrs", "tags")
