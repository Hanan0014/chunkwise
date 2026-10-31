from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import accounts, limits
from app.summary.models import Summary

PASSWORD = "correct horse battery"


def _sign_up(client: TestClient, session: Session, email: str) -> dict[str, str]:
    code = accounts.create_invite(session, max_uses=1)
    response = client.post(
        "/auth/signup", json={"invite_code": code, "email": email, "password": PASSWORD}
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _ready_document(client: TestClient, headers: dict[str, str], make_pdf, name: str) -> int:
    pages = [f"Topic {i} " + " ".join(f"idea{i}w{n}" for n in range(40)) for i in range(1, 11)]
    return client.post(
        "/documents", headers=headers, files={"file": (name, make_pdf(pages), "application/pdf")}
    ).json()["id"]


def test_the_owner_gets_a_summary_and_then_the_same_one_again(
    client: TestClient, session: Session, make_pdf
) -> None:
    alice = _sign_up(client, session, "alice@example.com")
    bob = _sign_up(client, session, "bob@example.com")
    document = _ready_document(client, alice, make_pdf, "notes.pdf")

    first = client.post(f"/documents/{document}/summary", headers=alice)

    assert first.status_code == 200
    body = first.json()
    assert body["document_id"] == document and body["sections"]
    section = body["sections"][0]
    assert set(section) == {"title", "points", "pages"}
    assert client.post(f"/documents/{document}/summary", headers=alice).json() == body
    assert client.post(f"/documents/{document}/summary", headers=bob).status_code == 404


def test_a_new_summary_needs_class_budget_but_a_saved_one_does_not(
    client: TestClient, session: Session, make_pdf
) -> None:
    alice = _sign_up(client, session, "alice@example.com")
    saved = _ready_document(client, alice, make_pdf, "saved.pdf")
    new = _ready_document(client, alice, make_pdf, "new.pdf")
    client.post(f"/documents/{saved}/summary", headers=alice)
    session.query(Summary).update({Summary.prompt_tokens: limits.DAILY_TOKEN_BUDGET})
    session.commit()

    refused = client.post(f"/documents/{new}/summary", headers=alice)

    assert refused.status_code == 429
    assert "class has used today's free AI allowance" in refused.json()["detail"]
    assert client.post(f"/documents/{saved}/summary", headers=alice).status_code == 200


def test_search_is_gone(client: TestClient, session: Session, make_pdf) -> None:
    alice = _sign_up(client, session, "alice@example.com")
    document = _ready_document(client, alice, make_pdf, "notes.pdf")

    assert client.get(f"/documents/{document}/search?q=idea", headers=alice).status_code == 404
