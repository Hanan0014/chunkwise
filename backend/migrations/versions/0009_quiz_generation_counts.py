"""Record what the model proposed and what passed, per quiz (ticket 14).

Revision ID: 0009_quiz_generation_counts
Revises: 0008_quiz_attempts
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009_quiz_generation_counts"
down_revision: str | None = "0008_quiz_attempts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

COLUMNS = ["questions_proposed", "questions_valid", "questions_checked", "questions_supported"]


def upgrade() -> None:
    # Quizzes made before T14 were not counted; they read as 0.
    for name in COLUMNS:
        op.add_column("quizzes", sa.Column(name, sa.Integer(), nullable=False, server_default="0"))
        op.alter_column("quizzes", name, server_default=None)


def downgrade() -> None:
    for name in reversed(COLUMNS):
        op.drop_column("quizzes", name)
