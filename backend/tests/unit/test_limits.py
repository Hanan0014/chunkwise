from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import limits
from app.accounts.models import User
from app.ingest.models import Chunk, Document, DocumentPage
from app.quiz.models import Quiz, QuizAttempt, QuizQuestion

NOW = datetime(2026, 10, 31, 12, 0, tzinfo=UTC)


def _user(session: Session, email: str = "a@example.com") -> int:
    user = User(email=email, password_hash="not-used-here")
    session.add(user)
    session.commit()
    return user.id


def _document(session: Session, owner: int, uploaded: datetime = NOW) -> int:
    document = Document(
        owner_id=owner, filename="notes.pdf", page_count=1, status="ready", created_at=uploaded
    )
    session.add(document)
    session.commit()
    return document.id


def _quiz(session: Session, document: int, made: datetime = NOW, tokens: int = 9000) -> int:
    owner = session.get(Document, document).owner_id
    quiz = Quiz(
        owner_id=owner,
        document_id=document,
        level="medium",
        model="fake",
        llm_calls=4,
        prompt_tokens=tokens // 2,
        completion_tokens=tokens - tokens // 2,
        questions_proposed=12,
        questions_valid=12,
        questions_checked=10,
        questions_supported=10,
        created_at=made,
    )
    session.add(quiz)
    session.commit()
    return quiz.id


def test_a_student_under_the_limit_may_generate(session: Session) -> None:
    owner = _user(session)
    _quiz(session, _document(session, owner))

    limits.check_quiz(session, owner, now=NOW)
    allowance = limits.quiz_allowance(session, owner, now=NOW)

    assert (allowance.used, allowance.left, allowance.per_day) == (1, 2, 3)
    assert allowance.class_has_budget


def test_the_fourth_quiz_in_a_day_is_refused(session: Session) -> None:
    owner = _user(session)
    document = _document(session, owner)
    for _ in range(limits.QUIZZES_PER_STUDENT_PER_DAY):
        _quiz(session, document)

    with pytest.raises(limits.StudentLimitReached):
        limits.check_quiz(session, owner, now=NOW)
    assert limits.quiz_allowance(session, owner, now=NOW).left == 0


def test_the_class_token_cap_stops_everyone(session: Session) -> None:
    busy = _user(session, "busy@example.com")
    fresh = _user(session, "fresh@example.com")
    document = _document(session, busy)
    _quiz(session, document, tokens=limits.DAILY_TOKEN_BUDGET)  # the class used today's budget

    with pytest.raises(limits.ClassLimitReached):
        limits.check_quiz(session, fresh, now=NOW)
    assert not limits.quiz_allowance(session, fresh, now=NOW).class_has_budget


def test_a_new_day_resets_the_counts(session: Session) -> None:
    owner = _user(session)
    document = _document(session, owner)
    yesterday = NOW - timedelta(days=1)
    for _ in range(limits.QUIZZES_PER_STUDENT_PER_DAY):
        _quiz(session, document, made=yesterday, tokens=limits.DAILY_TOKEN_BUDGET)

    limits.check_quiz(session, owner, now=NOW)
    assert limits.quiz_allowance(session, owner, now=NOW).left == 3


def test_the_day_starts_at_midnight_utc(session: Session) -> None:
    owner = _user(session)
    document = _document(session, owner)
    for _ in range(limits.QUIZZES_PER_STUDENT_PER_DAY):
        _quiz(session, document, made=datetime(2026, 10, 30, 23, 59, tzinfo=UTC))

    limits.check_quiz(session, owner, now=datetime(2026, 10, 31, 0, 1, tzinfo=UTC))


def test_documents_older_than_seven_days_are_purged_with_everything_made_from_them(
    session: Session,
) -> None:
    owner = _user(session)
    old = _document(session, owner, uploaded=NOW - timedelta(days=8))
    recent = _document(session, owner, uploaded=NOW - timedelta(days=6))
    for document in (old, recent):
        session.add(DocumentPage(document_id=document, page_number=1, text="text"))
        session.add(Chunk(document_id=document, page_number=1, text="text", embedding=[0.0] * 384))
        quiz_id = _quiz(session, document)
        session.add(
            QuizQuestion(
                quiz_id=quiz_id,
                position=1,
                question="q",
                options=["a", "b", "c", "d"],
                correct_option=0,
                explanation="e",
                source_page=1,
                level="medium",
            )
        )
        session.add(QuizAttempt(quiz_id=quiz_id, answers=[0], score=1, total=1))
    session.commit()

    removed = limits.purge_expired(session, now=NOW)

    assert removed == 1
    assert session.scalars(select(Document.id)).all() == [recent]
    for model in (DocumentPage, Chunk, Quiz, QuizQuestion, QuizAttempt):
        assert session.scalar(select(func.count()).select_from(model)) == 1, model.__name__
