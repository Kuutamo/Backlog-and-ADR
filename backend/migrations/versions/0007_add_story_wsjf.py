"""Lisää tarinoille WSJF-pisteet (B-06)

Revision ID: 0007
Revises: 0006
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Muokattu Fibonacci (ADR-016). Kirjoitettu tähän eikä tuotu mallista, jotta migraatio ei muutu,
# jos malli myöhemmin muuttuu.
SCALE = "1, 2, 3, 5, 8, 13, 20"
FIELDS = ("business_value", "time_criticality", "risk_reduction", "job_size")


def upgrade() -> None:
    # Olemassa olevat tarinat jäävät pisteyttämättömiksi (NULL). Sarakkeet ovat vapaaehtoisia, joten
    # edellinen sovellusversio voi yhä tallentaa tarinoita (ADR-013).
    for field in FIELDS:
        op.add_column("stories", sa.Column(field, sa.SmallInteger(), nullable=True))
        op.create_check_constraint(f"ck_stories_{field}", "stories", f"{field} IN ({SCALE})")


def downgrade() -> None:
    for field in reversed(FIELDS):
        op.drop_constraint(f"ck_stories_{field}", "stories", type_="check")
        op.drop_column("stories", field)
