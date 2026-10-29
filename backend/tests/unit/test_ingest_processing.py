from fakes.embedder import BrokenEmbedder, FakeEmbedder
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import ingest
from app.accounts.models import User
from app.adapters.embedder import DIMENSIONS
from app.ingest.models import Chunk, Document


def _owner(session: Session) -> int:
    user = User(email="a@example.com", password_hash="not-used-here")
    session.add(user)
    session.commit()
    return user.id


def _status(session: Session, owner: int) -> tuple[str, str | None]:
    document = ingest.list_documents(session, owner)[0]
    return document.status, document.error


def _chunks(session: Session) -> list[Chunk]:
    return list(session.scalars(select(Chunk).order_by(Chunk.id)))


def test_chunks_stay_on_their_page_and_within_the_size_limit() -> None:
    long_page = " ".join(f"w{i}" for i in range(450))

    chunks = ingest.chunk_pages([long_page, "", "Short last page"], max_words=200, overlap_words=40)

    assert [c.page_number for c in chunks] == [1, 1, 1, 3]
    assert all(len(c.text.split()) <= 200 for c in chunks)
    assert chunks[0].text.split()[-40:] == chunks[1].text.split()[:40]  # the overlap
    assert chunks[2].text.split()[-1] == "w449"  # nothing is lost at the end
    assert chunks[3].text == "Short last page"


def test_a_new_upload_waits_in_the_queue(session: Session, make_pdf) -> None:
    owner = _owner(session)

    document = ingest.add_document(session, owner, "notes.pdf", make_pdf(["Alpha"]))

    assert (document.status, document.error) == ("queued", None)


def test_processing_stores_embedded_chunks_and_ends_ready(session: Session, make_pdf) -> None:
    owner = _owner(session)
    document = ingest.add_document(session, owner, "notes.pdf", make_pdf(["Alpha", "", "Gamma"]))

    ingest.process_document(session, document.id, FakeEmbedder())

    assert _status(session, owner) == ("ready", None)
    chunks = _chunks(session)
    assert [(c.page_number, c.text) for c in chunks] == [(1, "Alpha"), (3, "Gamma")]
    assert all(len(c.embedding) == DIMENSIONS for c in chunks)


def test_processing_twice_does_not_duplicate_chunks(session: Session, make_pdf) -> None:
    owner = _owner(session)
    document = ingest.add_document(session, owner, "notes.pdf", make_pdf(["Alpha", "Beta"]))

    ingest.process_document(session, document.id, FakeEmbedder())
    ingest.process_document(session, document.id, FakeEmbedder())

    assert [c.text for c in _chunks(session)] == ["Alpha", "Beta"]
    assert _status(session, owner) == ("ready", None)


def test_a_failure_ends_failed_with_a_reason_and_keeps_no_chunks(
    session: Session, make_pdf
) -> None:
    owner = _owner(session)
    document = ingest.add_document(session, owner, "notes.pdf", make_pdf(["Alpha"]))

    ingest.process_document(session, document.id, BrokenEmbedder())

    status, error = _status(session, owner)
    assert status == "failed"
    assert error is not None and "upload" in error
    assert _chunks(session) == []


def test_jobs_cut_off_by_a_restart_are_marked_failed(session: Session, make_pdf) -> None:
    owner = _owner(session)
    for name in ["ready.pdf", "processing.pdf", "queued.pdf"]:
        ingest.add_document(session, owner, name, make_pdf(["Alpha"]))
    documents = {d.filename: d for d in session.scalars(select(Document))}
    documents["ready.pdf"].status = "ready"
    documents["processing.pdf"].status = "processing"
    session.commit()

    ingest.fail_interrupted_jobs(session)

    statuses = {d.filename: (d.status, d.error) for d in ingest.list_documents(session, owner)}
    assert statuses["ready.pdf"] == ("ready", None)
    for name in ["processing.pdf", "queued.pdf"]:
        status, error = statuses[name]
        assert status == "failed"
        assert error is not None and "restarted" in error
