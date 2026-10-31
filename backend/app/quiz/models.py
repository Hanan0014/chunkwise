from datetime import datetime

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Quiz(Base):
    """A quiz from one document, or from a course's documents (T18): exactly one is set."""

    __tablename__ = "quizzes"
    __table_args__ = (
        CheckConstraint("(document_id IS NULL) <> (course_id IS NULL)", name="quizzes_one_source"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    document_id: Mapped[int | None] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    course_id: Mapped[int | None] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), index=True
    )
    level: Mapped[str] = mapped_column(String(20))
    model: Mapped[str] = mapped_column(String(100))
    # Totals over every LLM call for this quiz, retries included (feeds the daily limits, T16).
    llm_calls: Mapped[int]
    prompt_tokens: Mapped[int]
    completion_tokens: Mapped[int]
    # What the model did, for quality tracking (T14): questions it wrote, how many had a valid
    # shape, how many the grounding check saw, and how many it found supported.
    questions_proposed: Mapped[int]
    questions_valid: Mapped[int]
    questions_checked: Mapped[int]
    questions_supported: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    quiz_id: Mapped[int] = mapped_column(ForeignKey("quizzes.id", ondelete="CASCADE"), index=True)
    position: Mapped[int]  # 1 to 10, the order shown to the student
    question: Mapped[str] = mapped_column(Text)
    options: Mapped[list[str]] = mapped_column(JSON)
    correct_option: Mapped[int]  # index into options
    explanation: Mapped[str] = mapped_column(Text)
    source_page: Mapped[int]
    source_name: Mapped[str | None] = mapped_column(String(255))  # the PDF; empty before T18
    level: Mapped[str] = mapped_column(String(20))  # easy, medium or hard


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    quiz_id: Mapped[int] = mapped_column(ForeignKey("quizzes.id", ondelete="CASCADE"), index=True)
    answers: Mapped[list[int | None]] = mapped_column(
        JSON
    )  # option index per question; None = blank
    score: Mapped[int]
    total: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
