"""Modules (called courses in code): grouping PDFs and quizzing across them (T18)."""

import re
from datetime import UTC, datetime, timedelta

import pytest
from fakes.embedder import FakeEmbedder
from fakes.llm import FakeLLM
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import ingest, limits, quiz, retrieval
from app.accounts.models import User
from app.quiz.models import Quiz


def _user(session: Session, email: str = "a@example.com") -> int:
    user = User(email=email, password_hash="not-used-here")
    session.add(user)
    session.commit()
    return user.id


def _pages(tag: str, count: int) -> list[str]:
    return [
        f"{tag} topic {i} " + " ".join(f"{tag}{i}w{n}" for n in range(40))
        for i in range(1, count + 1)
    ]


def _ready(
    session: Session, owner: int, name: str, make_pdf, course: int | None, pages: int = 6
) -> int:
    document = ingest.add_document(
        session, owner, name, make_pdf(_pages(name.split(".")[0], pages)), course_id=course
    )
    ingest.process_document(session, document.id, FakeEmbedder())
    return document.id


def test_a_student_creates_modules_and_sees_only_their_own(session: Session) -> None:
    owner = _user(session)
    other = _user(session, "b@example.com")

    hci = ingest.create_course(session, owner, "  HCI ")
    ingest.create_course(session, other, "HCI")  # another student may use the same name

    assert (hci.name, hci.document_count) == ("HCI", 0)
    assert [c.name for c in ingest.list_courses(session, owner)] == ["HCI"]
    with pytest.raises(ingest.CourseNameTaken):
        ingest.create_course(session, owner, "HCI")


def test_a_pdf_is_uploaded_into_a_module_or_moved_into_one(session: Session, make_pdf) -> None:
    owner = _user(session)
    hci = ingest.create_course(session, owner, "HCI").id
    first = ingest.add_document(session, owner, "a.pdf", make_pdf(["Alpha"]), course_id=hci)
    second = ingest.add_document(session, owner, "b.pdf", make_pdf(["Beta"]))

    moved = ingest.assign_course(session, owner, second.id, hci)

    assert (first.course_id, second.course_id, moved.course_id) == (hci, None, hci)
    assert ingest.list_courses(session, owner)[0].document_count == 2
    assert ingest.assign_course(session, owner, second.id, None).course_id is None


def test_another_students_module_cannot_be_used(session: Session, make_pdf) -> None:
    owner = _user(session)
    other = _user(session, "b@example.com")
    theirs = ingest.create_course(session, other, "Theirs").id
    mine = ingest.add_document(session, owner, "a.pdf", make_pdf(["Alpha"]))

    with pytest.raises(ingest.CourseNotFound):
        ingest.add_document(session, owner, "b.pdf", make_pdf(["Beta"]), course_id=theirs)
    with pytest.raises(ingest.CourseNotFound):
        ingest.assign_course(session, owner, mine.id, theirs)
    with pytest.raises(retrieval.CourseNotFound):
        retrieval.spread_course(session, owner, theirs, 10)
    with pytest.raises(quiz.CourseNotFound):
        quiz.generate_course_quiz(session, owner, theirs, FakeLLM())


def test_spread_takes_chunks_from_every_pdf_in_the_module(session: Session, make_pdf) -> None:
    owner = _user(session)
    hci = ingest.create_course(session, owner, "HCI").id
    for name in ("one.pdf", "two.pdf", "three.pdf"):
        _ready(session, owner, name, make_pdf, hci)

    chunks = retrieval.spread_course(session, owner, hci, 10)

    assert len(chunks) == 10
    assert {c.source for c in chunks} == {"one.pdf", "two.pdf", "three.pdf"}


def test_a_module_quiz_cites_every_pdf_with_its_real_page(session: Session, make_pdf) -> None:
    owner = _user(session)
    hci = ingest.create_course(session, owner, "HCI").id
    for name, pages in (("one.pdf", 12), ("two.pdf", 4), ("three.pdf", 8)):
        _ready(session, owner, name, make_pdf, hci, pages)
    llm = FakeLLM()

    made = quiz.generate_course_quiz(session, owner, hci, llm, "hard")

    assert (made.course_id, made.document_id, made.level, len(made.questions)) == (
        hci,
        None,
        "hard",
        10,
    )
    assert {q.source_name for q in made.questions} == {"one.pdf", "two.pdf", "three.pdf"}
    for q in made.questions:  # the page exists in that PDF, and its text is that page's
        prefix = q.source_name.split(".")[0]
        assert q.source_page <= {"one": 12, "two": 4, "three": 8}[prefix]
    generation = [p for p in llm.prompts if p.startswith("Write ")]
    for prompt in generation:  # labels are unique within a call, so pages cannot collide
        labels = re.findall(r"\[Page (\d+)\]", prompt)
        assert len(labels) == len(set(labels))
    assert quiz.get_quiz(session, owner, made.id) == made


def test_a_single_pdf_quiz_names_its_pdf(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready(session, owner, "solo.pdf", make_pdf, None, pages=20)

    made = quiz.generate_quiz(session, owner, document, FakeLLM())

    assert {q.source_name for q in made.questions} == {"solo.pdf"}
    assert (made.document_id, made.course_id) == (document, None)


def test_module_quizzes_count_toward_the_limit_and_are_purged(session: Session, make_pdf) -> None:
    owner = _user(session)
    hci = ingest.create_course(session, owner, "HCI").id
    _ready(session, owner, "one.pdf", make_pdf, hci)
    made = quiz.generate_course_quiz(session, owner, hci, FakeLLM())
    attempt = quiz.submit_attempt(
        session, owner, made.id, [q.correct_option for q in made.questions]
    )

    assert limits.quiz_allowance(session, owner).used == 1
    assert quiz.list_attempts(session, owner)[0].filename == "Module: HCI"
    assert attempt.results[0].source_name == "one.pdf"

    later = datetime.now(UTC) + limits.RETENTION + timedelta(days=1)
    limits.purge_expired(session, now=later)
    assert session.scalars(select(Quiz.id)).all() == []
