"""The student's order of their PDFs (ticket 19 revision).

Revision ID: 0011_document_position
Revises: 0010_courses
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011_document_position"
down_revision: str | None = "0010_courses"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "documents", sa.Column("position", sa.Integer(), nullable=False, server_default="0")
    )
    # Existing PDFs keep their upload order.
    op.execute("UPDATE documents SET position = id")
    op.alter_column("documents", "position", server_default=None)


def downgrade() -> None:
    op.drop_column("documents", "position")
