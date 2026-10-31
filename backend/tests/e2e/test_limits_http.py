from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import accounts, limits
from app.ingest.models import Document
from app.main import app

PASSWORD = "correct horse battery"


def _sign_up(client: TestClient, session: Session, email: str) -> dict[str, str]:
    code = accounts.create_invite(session, max_uses=1)
    response = client.post(
        "/auth/signup", json={"invite_code": code, "email": email, "password": PASSWORD}
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _ready_document(client: TestClient, headers: dict[str, str], make_pdf) -> int:
    pages = [f"Topic {i} " + " ".join(f"idea{i}w{n}" for n in range(40)) for i in range(1, 21)]
    return client.post(
        "/documents",
        headers=headers,
        files={"file": ("notes.pdf", make_pdf(pages), "application/pdf")},
    ).json()["id"]


def test_the_allowance_counts_down_and_the_fourth_quiz_is_refused(
    client: TestClient, session: Session, make_pdf
) -> None:
    alice = _sign_up(client, session, "alice@example.com")
    document = _ready_document(client, alice, make_pdf)
    url = f"/documents/{document}/quizzes"

    assert client.get("/quiz-allowance", headers=alice).json() == {
        "used": 0,
        "per_day": 3,
        "left": 3,
        "class_has_budget": True,
    }
    for _ in range(limits.QUIZZES_PER_STUDENT_PER_DAY):
        assert client.post(url, headers=alice).status_code == 201
    refused = client.post(url, headers=alice)

    assert refused.status_code == 429
    assert "Come back tomorrow" in refused.json()["detail"]
    assert client.get("/quiz-allowance", headers=alice).json()["left"] == 0
    assert client.get("/quiz-allowance").status_code == 401


def test_expired_documents_are_purged_when_the_api_starts(session: Session, make_pdf) -> None:
    owner = accounts.sign_up(session, accounts.create_invite(session, 1), "a@example.com", PASSWORD)
    old = Document(
        owner_id=owner.id,
        filename="old.pdf",
        page_count=1,
        status="ready",
        created_at=datetime.now(UTC) - timedelta(days=8),
    )
    recent = Document(owner_id=owner.id, filename="recent.pdf", page_count=1, status="ready")
    session.add_all([old, recent])
    session.commit()

    with TestClient(app):  # starting the app runs the purge
        pass

    assert session.scalars(select(Document.filename)).all() == ["recent.pdf"]
