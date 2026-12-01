"""Lisää tarinoille ja ADR:ille tila (B-02, B-05, A-02)

Revision ID: 0003
Revises: 0002
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "stories",
        sa.Column("status", sa.String(length=20), server_default="backlog", nullable=False),
    )
    op.create_check_constraint(
        "ck_stories_status", "stories", "status IN ('backlog', 'in_progress', 'done')"
    )

    op.add_column(
        "adrs",
        sa.Column("status", sa.String(length=20), server_default="proposed", nullable=False),
    )
    op.create_check_constraint(
        "ck_adrs_status",
        "adrs",
        "status IN ('proposed', 'accepted', 'rejected', 'superseded')",
    )
    op.add_column(
        "adrs",
        sa.Column(
            "status_changed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("clock_timestamp()"),
            nullable=False,
        ),
    )
    # Olemassa olevat ADR:t ovat olleet ehdotettuja luonnistaan asti.
    op.execute("UPDATE adrs SET status_changed_at = created_at")
    op.add_column("adrs", sa.Column("superseded_by", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_adrs_superseded_by", "adrs", "adrs", ["superseded_by"], ["number"])
    op.create_check_constraint(
        "ck_adrs_superseded_by",
        "adrs",
        "(status = 'superseded') = (superseded_by IS NOT NULL)",
    )


def downgrade() -> None:
    op.drop_constraint("ck_adrs_superseded_by", "adrs", type_="check")
    op.drop_constraint("fk_adrs_superseded_by", "adrs", type_="foreignkey")
    op.drop_column("adrs", "superseded_by")
    op.drop_column("adrs", "status_changed_at")
    op.drop_constraint("ck_adrs_status", "adrs", type_="check")
    op.drop_column("adrs", "status")
    op.drop_constraint("ck_stories_status", "stories", type_="check")
    op.drop_column("stories", "status")
