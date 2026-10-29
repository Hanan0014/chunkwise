from collections.abc import Callable, Iterator

import pytest
from fakes.embedder import FakeEmbedder
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.accounts.models  # noqa: F401  (registers the accounts tables on Base)
import app.ingest.models  # noqa: F401  (registers the document tables on Base)
from app.config import get_settings
from app.db import session as db_session
from app.db.base import Base
from app.main import app
from app.web.documents import get_embedder


@pytest.fixture(autouse=True)
def jwt_secret(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("JWT_SECRET", "test-secret-that-is-long-enough-for-hs256")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def engine(monkeypatch: pytest.MonkeyPatch):
    # One shared in-memory SQLite database per test; StaticPool keeps it alive across sessions.
    # Every session the app opens uses it, so no test can reach a real database.
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    monkeypatch.setattr(db_session, "get_engine", lambda: engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine) -> Iterator[Session]:
    with Session(engine) as session:
        yield session


@pytest.fixture
def client() -> Iterator[TestClient]:
    app.dependency_overrides[get_embedder] = FakeEmbedder
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_embedder, None)


@pytest.fixture
def make_pdf() -> Callable[[list[str]], bytes]:
    return build_pdf


def build_pdf(pages: list[str]) -> bytes:
    """A minimal real PDF with one line of text per page; an empty string makes a page with no text.

    Written by hand so tests need no private PDFs and no PDF-writing library.
    """
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    kids = []
    for text in pages:
        content = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET" if text else ""
        objects.append(f"<< /Length {len(content)} >>\nstream\n{content}\nendstream")
        objects.append(
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {len(objects)} 0 R >>"
        )
        kids.append(f"{len(objects)} 0 R")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(pages)} >>"

    pdf = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += f"{number} 0 obj\n{body}\nendobj\n".encode()
    xref_at = len(pdf)
    pdf += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    pdf += b"".join(f"{offset:010d} 00000 n \n".encode() for offset in offsets)
    pdf += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n".encode()
    pdf += f"startxref\n{xref_at}\n%%EOF\n".encode()
    return pdf
