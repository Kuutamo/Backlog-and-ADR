"""Lisää tarinoille prioriteetti MoSCoW-asteikolla (B-04)

Revision ID: 0005
Revises: 0004
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Olemassa olevat tarinat jäävät priorisoimattomiksi (NULL).
    op.add_column("stories", sa.Column("priority", sa.String(length=10), nullable=True))
    op.create_check_constraint(
        "ck_stories_priority", "stories", "priority IN ('must', 'should', 'could', 'wont')"
    )


def downgrade() -> None:
    op.drop_constraint("ck_stories_priority", "stories", type_="check")
    op.drop_column("stories", "priority")
