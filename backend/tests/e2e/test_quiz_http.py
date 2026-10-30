from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import accounts

PASSWORD = "correct horse battery"


def _sign_up(client: TestClient, session: Session, email: str) -> dict[str, str]:
    code = accounts.create_invite(session, max_uses=1)
    response = client.post(
        "/auth/signup", json={"invite_code": code, "email": email, "password": PASSWORD}
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _ready_document(client: TestClient, headers: dict[str, str], make_pdf) -> int:
    pages = [f"Topic {i} " + " ".join(f"idea{i}w{n}" for n in range(40)) for i in range(1, 21)]
    response = client.post(
        "/documents",
        headers=headers,
        files={"file": ("notes.pdf", make_pdf(pages), "application/pdf")},
    )
    return response.json()["id"]  # the background job has made it ready by now


def test_owner_generates_and_reads_back_a_quiz(
    client: TestClient, session: Session, make_pdf
) -> None:
    alice = _sign_up(client, session, "alice@example.com")
    bob = _sign_up(client, session, "bob@example.com")
    document = _ready_document(client, alice, make_pdf)

    generated = client.post(f"/documents/{document}/quizzes", headers=alice)

    assert generated.status_code == 201
    body = generated.json()
    assert (body["level"], len(body["questions"])) == ("medium", 10)
    assert client.get(f"/quizzes/{body['id']}", headers=alice).json() == body
    assert client.get(f"/quizzes/{body['id']}", headers=bob).status_code == 404
    assert client.post(f"/documents/{document}/quizzes", headers=bob).status_code == 404
    assert client.post(f"/documents/{document}/quizzes").status_code == 401


def test_the_student_picks_the_level(client: TestClient, session: Session, make_pdf) -> None:
    alice = _sign_up(client, session, "alice@example.com")
    document = _ready_document(client, alice, make_pdf)
    url = f"/documents/{document}/quizzes"

    hard = client.post(url, json={"level": "hard"}, headers=alice).json()

    assert hard["level"] == "hard"
    assert {q["level"] for q in hard["questions"]} == {"hard"}
    assert client.post(url, json={"level": "expert"}, headers=alice).status_code == 422
