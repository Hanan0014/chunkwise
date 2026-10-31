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


def _upload(client: TestClient, headers, name: str, make_pdf, module: int | None = None) -> dict:
    tag = name.split(".")[0]
    pages = [
        f"{tag} topic {i} " + " ".join(f"{tag}{i}w{n}" for n in range(40)) for i in range(1, 7)
    ]
    data = {"course_id": str(module)} if module is not None else {}
    return client.post(
        "/documents",
        headers=headers,
        data=data,
        files={"file": (name, make_pdf(pages), "application/pdf")},
    )


def test_a_module_groups_pdfs_and_makes_one_quiz_across_them(
    client: TestClient, session: Session, make_pdf
) -> None:
    alice = _sign_up(client, session, "alice@example.com")
    bob = _sign_up(client, session, "bob@example.com")

    module = client.post("/modules", json={"name": "HCI"}, headers=alice)
    assert module.status_code == 201
    hci = module.json()["id"]
    assert client.post("/modules", json={"name": "HCI"}, headers=alice).status_code == 409
    for name in ("one.pdf", "two.pdf"):
        assert _upload(client, alice, name, make_pdf, hci).json()["course_id"] == hci
    loose = _upload(client, alice, "three.pdf", make_pdf).json()
    moved = client.put(f"/documents/{loose['id']}/module", json={"course_id": hci}, headers=alice)
    assert moved.json()["course_id"] == hci
    assert client.get("/modules", headers=alice).json() == [
        {"id": hci, "name": "HCI", "document_count": 3}
    ]

    made = client.post(f"/modules/{hci}/quizzes", json={"level": "hard"}, headers=alice)

    assert made.status_code == 201
    body = made.json()
    assert (body["course_id"], body["document_id"], len(body["questions"])) == (hci, None, 10)
    assert {q["source_name"] for q in body["questions"]} == {"one.pdf", "two.pdf", "three.pdf"}
    assert client.get("/modules", headers=bob).json() == []
    assert client.post(f"/modules/{hci}/quizzes", headers=bob).status_code == 404
    assert _upload(client, bob, "x.pdf", make_pdf, hci).status_code == 404
    assert client.post("/modules", json={"name": "  "}, headers=alice).status_code == 422
