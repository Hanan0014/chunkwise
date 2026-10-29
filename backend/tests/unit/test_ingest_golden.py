"""Per-page text checked against real PDFs in evals/golden/.

The PDFs are private and git-ignored, so these tests skip wherever the files are missing (e.g. CI).
Each expected phrase was read off the rendered page by eye (T07).
"""

from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app import ingest
from app.accounts.models import User

GOLDEN = Path(__file__).parents[2] / "evals" / "golden"


def _golden(name: str) -> bytes:
    path = GOLDEN / name
    if not path.exists():
        pytest.skip(f"private golden PDF {name} is not on this machine")
    return path.read_bytes()


@pytest.fixture
def owner(session: Session) -> int:
    user = User(email="a@example.com", password_hash="not-used-here")
    session.add(user)
    session.commit()
    return user.id


@pytest.mark.parametrize(
    ("name", "page", "phrases"),
    [
        # text-heavy notes
        ("is2205-questions.pdf", 3, ["Part 4: Lecture 04", "onSaveInstanceState(Bundle)"]),
        # notes with code file names and a small diagram
        ("is2205-companion.pdf", 1, ["MainActivity.kt", "Gradle builds the app."]),
        # slide deck exported from PowerPoint
        (
            "10-Evaluation.pdf",
            20,
            ["2. Expert-Based Methods (Inspection)", "Pluralistic Walkthrough"],
        ),
    ],
)
def test_text_per_page_matches_the_source(
    session: Session, owner: int, name: str, page: int, phrases: list[str]
) -> None:
    document = ingest.add_document(session, owner, name, _golden(name))

    text = ingest.read_pages(session, owner, document.id)[page - 1]

    for phrase in phrases:
        assert phrase in text


def test_deck_with_some_picture_only_slides_is_accepted(session: Session, owner: int) -> None:
    name = "L9 -Usability Heuristics.pdf"
    document = ingest.add_document(session, owner, name, _golden(name))

    pages = ingest.read_pages(session, owner, document.id)

    assert document.page_count == 54
    assert pages[7] == ""  # page 8 is a picture with no text
    assert "Button with Progress" in pages[9]
