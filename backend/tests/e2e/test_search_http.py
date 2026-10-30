from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import accounts

PASSWORD = "correct horse battery"


@pytest.fixture
def session(postgres) -> Iterator[Session]:
    """Search needs pgvector's distance operator, which SQLite does not have."""
    with Session(postgres) as session:
        yield session


def _sign_up(client: TestClient, session: Session, email: str) -> dict[str, str]:
    code = accounts.create_invite(session, max_uses=1)
    response = client.post(
        "/auth/signup", json={"invite_code": code, "email": email, "password": PASSWORD}
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _upload(client: TestClient, headers: dict[str, str], name: str, data: bytes):
    return client.post(
        "/documents", headers=headers, files={"file": (name, data, "application/pdf")}
    )


def test_owner_can_search_a_processed_document(
    session: Session, client: TestClient, make_pdf
) -> None:
    alice = _sign_up(client, session, "alice@example.com")
    bob = _sign_up(client, session, "bob@example.com")
    document = _upload(client, alice, "notes.pdf", make_pdf(["Alpha", "Beta"])).json()
    url = f"/documents/{document['id']}/search"

    results = client.get(url, params={"q": "Beta", "k": 1}, headers=alice).json()

    assert [(r["page_number"], r["text"]) for r in results] == [(2, "Beta")]
    assert client.get(url, params={"q": "Beta"}, headers=bob).status_code == 404
    assert client.get(url, params={"q": "Beta"}).status_code == 401
