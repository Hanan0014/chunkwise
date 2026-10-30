from collections.abc import Iterator

import pytest
from fakes.embedder import FakeEmbedder
from sqlalchemy.orm import Session

from app import ingest, retrieval
from app.accounts.models import User


@pytest.fixture
def session(postgres) -> Iterator[Session]:
    """Retrieval needs pgvector's distance operator, which SQLite does not have."""
    with Session(postgres) as session:
        yield session


def _user(session: Session, email: str) -> int:
    user = User(email=email, password_hash="not-used-here")
    session.add(user)
    session.commit()
    return user.id


def _ready_document(session: Session, owner: int, pages: list[str], make_pdf) -> int:
    document = ingest.add_document(session, owner, "notes.pdf", make_pdf(pages))
    ingest.process_document(session, document.id, FakeEmbedder())
    return document.id


def test_closest_chunk_comes_first_with_its_page(session: Session, make_pdf) -> None:
    owner = _user(session, "a@example.com")
    document = _ready_document(session, owner, ["Alpha", "Beta", "Gamma"], make_pdf)

    results = retrieval.search(session, owner, document, "Beta", FakeEmbedder())

    assert (results[0].page_number, results[0].text) == (2, "Beta")
    assert results[0].score == pytest.approx(1.0)  # the fake gives identical text the same vector
    scores = [r.score for r in results]
    assert scores == sorted(scores, reverse=True)


def test_returns_at_most_k_chunks(session: Session, make_pdf) -> None:
    owner = _user(session, "a@example.com")
    document = _ready_document(session, owner, ["One", "Two", "Three", "Four"], make_pdf)

    assert len(retrieval.search(session, owner, document, "Two", FakeEmbedder(), k=2)) == 2
    assert len(retrieval.search(session, owner, document, "Two", FakeEmbedder(), k=10)) == 4


def test_only_the_owner_can_search_a_document(session: Session, make_pdf) -> None:
    owner = _user(session, "a@example.com")
    other = _user(session, "b@example.com")
    document = _ready_document(session, owner, ["Private notes"], make_pdf)

    with pytest.raises(retrieval.DocumentNotFound):
        retrieval.search(session, other, document, "Private notes", FakeEmbedder())
    with pytest.raises(retrieval.DocumentNotFound):
        retrieval.search(session, owner, document + 1, "anything", FakeEmbedder())


def test_a_document_not_processed_yet_has_no_results(session: Session, make_pdf) -> None:
    owner = _user(session, "a@example.com")
    document = ingest.add_document(session, owner, "notes.pdf", make_pdf(["Alpha"]))

    assert retrieval.search(session, owner, document.id, "Alpha", FakeEmbedder()) == []
