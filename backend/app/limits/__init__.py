"""Limits module: may this student generate a quiz or a summary now; purge expired data.

Daily counters (read from the quizzes each day produced), the class-wide token budget and the
7-day retention are hidden in here. The numbers and their math are in the decisions log (T16).
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.ingest.models import Document
from app.quiz.models import Quiz
from app.summary.models import Summary

QUIZZES_PER_STUDENT_PER_DAY = 3
DAILY_TOKEN_BUDGET = 160_000  # Groq's 200k a day, less 40k kept for eval runs
RETENTION = timedelta(days=7)


class LimitReached(Exception):
    """The message is safe to show to the student."""


class StudentLimitReached(LimitReached):
    def __init__(self) -> None:
        super().__init__(
            f"You have used your {QUIZZES_PER_STUDENT_PER_DAY} quizzes for today. "
            "Come back tomorrow (the count resets at 5:30 am Sri Lanka time)."
        )


class ClassLimitReached(LimitReached):
    def __init__(self) -> None:
        super().__init__(
            "The class has used today's free AI allowance. Please come back tomorrow "
            "(it resets at 5:30 am Sri Lanka time)."
        )


@dataclass(frozen=True)
class Allowance:
    used: int
    per_day: int
    left: int
    class_has_budget: bool


def quiz_allowance(session: Session, owner_id: int, now: datetime | None = None) -> Allowance:
    """How many quizzes this student has made today (UTC) and whether the class budget is left."""
    since = _start_of_day(now)
    used = session.scalar(
        select(func.count(Quiz.id)).where(Quiz.owner_id == owner_id, Quiz.created_at >= since)
    )
    return Allowance(
        used=used,
        per_day=QUIZZES_PER_STUDENT_PER_DAY,
        left=max(QUIZZES_PER_STUDENT_PER_DAY - used, 0),
        class_has_budget=_tokens_spent(session, since) < DAILY_TOKEN_BUDGET,
    )


def check_quiz(session: Session, owner_id: int, now: datetime | None = None) -> None:
    """Raise if this student may not generate another quiz today."""
    allowance = quiz_allowance(session, owner_id, now)
    if not allowance.class_has_budget:
        raise ClassLimitReached
    if allowance.left == 0:
        raise StudentLimitReached


def check_class_budget(session: Session, now: datetime | None = None) -> None:
    """Raise if the class has used today's token budget (a summary needs only this check)."""
    if _tokens_spent(session, _start_of_day(now)) >= DAILY_TOKEN_BUDGET:
        raise ClassLimitReached


def purge_expired(session: Session, now: datetime | None = None) -> int:
    """Delete documents uploaded more than 7 days ago, with everything made from them, and quizzes
    made more than 7 days ago (a course quiz is not tied to one document).

    The database cascades the deletes to pages, chunks, summaries, questions and attempts.
    Returns how many documents were deleted.
    """
    cutoff = (now or datetime.now(UTC)) - RETENTION
    removed = session.execute(delete(Document).where(Document.created_at < cutoff)).rowcount
    session.execute(delete(Quiz).where(Quiz.created_at < cutoff))
    session.commit()
    return removed


def _tokens_spent(session: Session, since: datetime) -> int:
    """Tokens used by quizzes and summaries made since this time, by the whole class."""
    return sum(
        session.scalar(
            select(func.coalesce(func.sum(model.prompt_tokens + model.completion_tokens), 0)).where(
                model.created_at >= since
            )
        )
        for model in (Quiz, Summary)
    )


def _start_of_day(now: datetime | None) -> datetime:
    return (now or datetime.now(UTC)).replace(hour=0, minute=0, second=0, microsecond=0)
