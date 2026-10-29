import pytest
from sqlalchemy.orm import Session

from app import ingest
from app.accounts.models import User


def _user(session: Session, email: str) -> int:
    user = User(email=email, password_hash="not-used-here")
    session.add(user)
    session.commit()
    return user.id


def test_upload_keeps_the_text_of_each_page(session: Session, make_pdf) -> None:
    owner = _user(session, "a@example.com")

    document = ingest.add_document(session, owner, "notes.pdf", make_pdf(["Alpha", "", "Gamma"]))

    assert (document.filename, document.page_count, document.status) == ("notes.pdf", 3, "uploaded")
    assert ingest.read_pages(session, owner, document.id) == ["Alpha", "", "Gamma"]
    assert ingest.list_documents(session, owner) == [document]


def test_library_lists_newest_first(session: Session, make_pdf) -> None:
    owner = _user(session, "a@example.com")
    first = ingest.add_document(session, owner, "first.pdf", make_pdf(["One"]))
    second = ingest.add_document(session, owner, "second.pdf", make_pdf(["Two"]))

    assert ingest.list_documents(session, owner) == [second, first]


def test_only_the_owner_can_see_a_document(session: Session, make_pdf) -> None:
    owner = _user(session, "a@example.com")
    other = _user(session, "b@example.com")
    document = ingest.add_document(session, owner, "notes.pdf", make_pdf(["Private"]))

    assert ingest.list_documents(session, other) == []
    with pytest.raises(ingest.DocumentNotFound):
        ingest.read_pages(session, other, document.id)


def test_mostly_scanned_pdf_is_rejected(session: Session, make_pdf) -> None:
    owner = _user(session, "a@example.com")

    with pytest.raises(ingest.ScannedPdf):
        ingest.add_document(session, owner, "scan.pdf", make_pdf(["Title", "", ""]))
    assert ingest.list_documents(session, owner) == []


def test_half_empty_pdf_is_accepted(session: Session, make_pdf) -> None:
    owner = _user(session, "a@example.com")

    document = ingest.add_document(session, owner, "slides.pdf", make_pdf(["Text", ""]))

    assert document.page_count == 2


def test_too_many_pages_is_rejected(session: Session, make_pdf) -> None:
    owner = _user(session, "a@example.com")
    ingest.add_document(session, owner, "max.pdf", make_pdf(["Page"] * ingest.MAX_PAGES))

    with pytest.raises(ingest.TooManyPages):
        ingest.add_document(session, owner, "long.pdf", make_pdf(["Page"] * (ingest.MAX_PAGES + 1)))


def test_oversized_file_is_rejected(session: Session, make_pdf) -> None:
    owner = _user(session, "a@example.com")
    padded = make_pdf(["Page"]) + b"\n" * ingest.MAX_BYTES

    with pytest.raises(ingest.FileTooLarge):
        ingest.add_document(session, owner, "big.pdf", padded)


def test_file_that_is_not_a_pdf_is_rejected(session: Session) -> None:
    owner = _user(session, "a@example.com")

    with pytest.raises(ingest.NotAPdf):
        ingest.add_document(session, owner, "notes.pdf", b"just some text, not a PDF")
