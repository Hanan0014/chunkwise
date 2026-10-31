"""Courses (shown as "Modules"): group a student's PDFs and quiz across them (ticket 18).

Revision ID: 0010_courses
Revises: 0009_quiz_generation_counts
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010_courses"
down_revision: str | None = "0009_quiz_generation_counts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "courses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "owner_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("owner_id", "name", name="courses_owner_name_unique"),
    )
    op.add_column(
        "documents",
        sa.Column(
            "course_id",
            sa.Integer(),
            sa.ForeignKey("courses.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index("ix_documents_course_id", "documents", ["course_id"])

    # Every quiz so far came from one document: its owner and file name come from there.
    op.add_column(
        "quizzes",
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE")),
    )
    op.execute(
        "UPDATE quizzes SET owner_id = documents.owner_id "
        "FROM documents WHERE quizzes.document_id = documents.id"
    )
    op.alter_column("quizzes", "owner_id", nullable=False)
    op.create_index("ix_quizzes_owner_id", "quizzes", ["owner_id"])
    op.alter_column("quizzes", "document_id", nullable=True)
    op.add_column(
        "quizzes",
        sa.Column(
            "course_id",
            sa.Integer(),
            sa.ForeignKey("courses.id", ondelete="CASCADE"),
            nullable=True,
        ),
    )
    op.create_index("ix_quizzes_course_id", "quizzes", ["course_id"])
    op.create_check_constraint(
        "quizzes_one_source", "quizzes", "(document_id IS NULL) <> (course_id IS NULL)"
    )

    op.add_column("quiz_questions", sa.Column("source_name", sa.String(255), nullable=True))
    op.execute(
        "UPDATE quiz_questions SET source_name = documents.filename "
        "FROM quizzes, documents "
        "WHERE quiz_questions.quiz_id = quizzes.id AND quizzes.document_id = documents.id"
    )


def downgrade() -> None:
    op.drop_column("quiz_questions", "source_name")
    op.execute("DELETE FROM quizzes WHERE course_id IS NOT NULL")
    op.drop_constraint("quizzes_one_source", "quizzes")
    op.drop_index("ix_quizzes_course_id", "quizzes")
    op.drop_column("quizzes", "course_id")
    op.alter_column("quizzes", "document_id", nullable=False)
    op.drop_index("ix_quizzes_owner_id", "quizzes")
    op.drop_column("quizzes", "owner_id")
    op.drop_index("ix_documents_course_id", "documents")
    op.drop_column("documents", "course_id")
    op.drop_table("courses")
