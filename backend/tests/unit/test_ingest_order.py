"""Deleting PDFs and keeping them in the student's chosen order (T19 revision)."""

import pytest
from fakes.embedder import FakeEmbedder
from fakes.llm import FakeLLM
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import ingest, quiz
from app.accounts.models import User
from app.ingest.models import Chunk, DocumentPage
from app.quiz.models import Quiz, QuizAttempt, QuizQuestion


def _user(session: Session, email: str = "a@example.com") -> int:
    user = User(email=email, password_hash="not-used-here")
    session.add(user)
    session.commit()
    return user.id


def _positions(session: Session, owner: int) -> dict[str, int]:
    return {d.filename: d.position for d in ingest.list_documents(session, owner)}


def test_a_new_upload_goes_after_the_others(session: Session, make_pdf) -> None:
    owner = _user(session)
    for name in ("one.pdf", "two.pdf", "three.pdf"):
        ingest.add_document(session, owner, name, make_pdf(["Alpha"]))

    positions = _positions(session, owner)

    assert positions["one.pdf"] < positions["two.pdf"] < positions["three.pdf"]


def test_the_student_reorders_their_pdfs(session: Session, make_pdf) -> None:
    owner = _user(session)
    ids = [
        ingest.add_document(session, owner, n, make_pdf(["Alpha"])).id
        for n in ("a.pdf", "b.pdf", "c.pdf")
    ]

    ingest.reorder_documents(session, owner, [ids[2], ids[0], ids[1]])
    ingest.add_document(session, owner, "d.pdf", make_pdf(["Alpha"]))

    by_position = sorted(ingest.list_documents(session, owner), key=lambda d: d.position)
    assert [d.filename for d in by_position] == ["c.pdf", "a.pdf", "b.pdf", "d.pdf"]


def test_only_the_owner_can_reorder_or_delete(session: Session, make_pdf) -> None:
    owner = _user(session)
    other = _user(session, "b@example.com")
    mine = ingest.add_document(session, owner, "a.pdf", make_pdf(["Alpha"])).id
    theirs = ingest.add_document(session, other, "x.pdf", make_pdf(["Beta"])).id

    with pytest.raises(ingest.DocumentNotFound):
        ingest.reorder_documents(session, owner, [theirs, mine])
    with pytest.raises(ingest.DocumentNotFound):
        ingest.delete_document(session, owner, theirs)
    assert [d.id for d in ingest.list_documents(session, other)] == [theirs]


def test_delete_removes_the_pdf_and_everything_made_from_it(session: Session, make_pdf) -> None:
    owner = _user(session)
    pages = [f"Topic {i} " + " ".join(f"idea{i}w{n}" for n in range(40)) for i in range(1, 9)]
    gone = ingest.add_document(session, owner, "gone.pdf", make_pdf(pages)).id
    kept = ingest.add_document(session, owner, "kept.pdf", make_pdf(pages)).id
    for document in (gone, kept):
        ingest.process_document(session, document, FakeEmbedder())
        made = quiz.generate_quiz(session, owner, document, FakeLLM())
        quiz.submit_attempt(session, owner, made.id, [q.correct_option for q in made.questions])

    ingest.delete_document(session, owner, gone)

    assert [d.id for d in ingest.list_documents(session, owner)] == [kept]
    for model in (DocumentPage, Chunk, Quiz, QuizQuestion, QuizAttempt):
        documents_left = session.scalar(select(func.count()).select_from(model))
        assert documents_left > 0, model.__name__  # kept.pdf's rows remain
    assert session.scalar(select(func.count(Quiz.id)).where(Quiz.document_id == gone)) == 0
    assert session.scalar(select(func.count(Chunk.id)).where(Chunk.document_id == gone)) == 0
