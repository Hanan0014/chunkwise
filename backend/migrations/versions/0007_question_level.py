"""Store the difficulty level on every quiz question (ticket 11).

Revision ID: 0007_question_level
Revises: 0006_quizzes
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_question_level"
down_revision: str | None = "0006_quizzes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Every quiz before T11 was generated at Medium.
    op.add_column(
        "quiz_questions",
        sa.Column("level", sa.String(20), nullable=False, server_default="medium"),
    )
    op.alter_column("quiz_questions", "level", server_default=None)


def downgrade() -> None:
    op.drop_column("quiz_questions", "level")
