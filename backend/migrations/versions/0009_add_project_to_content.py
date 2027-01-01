"""Liitä tarinat ja ADR:t projekteihin ja numeroi ADR:t projekteittain (P-02, ADR-017)

Revision ID: 0009
Revises: 0008
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Migraation 0008 luoma Backlog-and-ADR. Kirjoitettu tähän eikä tuotu mallista.
DEFAULT_PROJECT_ID = "00000000-0000-4000-8000-000000000001"


def _add_project_column(table: str) -> None:
    # Oletusarvo siirtää nykyiset rivit oletusprojektiin ja pitää edellisen sovellusversion
    # tallennukset toimivina, jos julkaisu palautetaan (ADR-013).
    op.add_column(
        table,
        sa.Column(
            "project_id",
            sa.Uuid(),
            nullable=False,
            server_default=sa.text(f"'{DEFAULT_PROJECT_ID}'::uuid"),
        ),
    )
    op.create_foreign_key(f"fk_{table}_project", table, "projects", ["project_id"], ["id"])
    op.create_index(f"ix_{table}_project_id", table, ["project_id"])


def upgrade() -> None:
    _add_project_column("stories")
    _add_project_column("adrs")

    # Numero yksilöi ADR:n vain projektin sisällä, ja korvaava ADR on samasta projektista.
    op.drop_constraint("fk_adrs_superseded_by", "adrs", type_="foreignkey")
    op.drop_constraint("adrs_number_key", "adrs", type_="unique")
    op.create_unique_constraint("uq_adrs_project_number", "adrs", ["project_id", "number"])
    op.create_foreign_key(
        "fk_adrs_superseded_by",
        "adrs",
        "adrs",
        ["project_id", "superseded_by"],
        ["project_id", "number"],
    )


def downgrade() -> None:
    # Onnistuu vain, jos ADR-numerot ovat yksikäsitteisiä kaikkien projektien yli.
    op.drop_constraint("fk_adrs_superseded_by", "adrs", type_="foreignkey")
    op.drop_constraint("uq_adrs_project_number", "adrs", type_="unique")
    op.create_unique_constraint("adrs_number_key", "adrs", ["number"])
    op.create_foreign_key("fk_adrs_superseded_by", "adrs", "adrs", ["superseded_by"], ["number"])
    for table in ("adrs", "stories"):
        op.drop_index(f"ix_{table}_project_id", table_name=table)
        op.drop_constraint(f"fk_{table}_project", table, type_="foreignkey")
        op.drop_column(table, "project_id")
