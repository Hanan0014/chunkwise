from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import accounts, ingest

PASSWORD = "correct horse battery"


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


def test_uploaded_pdf_appears_in_the_owners_library_only(
    client: TestClient, session: Session, make_pdf
) -> None:
    alice = _sign_up(client, session, "alice@example.com")
    bob = _sign_up(client, session, "bob@example.com")

    upload = _upload(client, alice, "notes.pdf", make_pdf(["Alpha", "Beta"]))

    assert upload.status_code == 201
    assert (upload.json()["filename"], upload.json()["status"]) == ("notes.pdf", "queued")
    library = client.get("/documents", headers=alice).json()  # the background job has run
    assert [(d["filename"], d["page_count"], d["status"]) for d in library] == [
        ("notes.pdf", 2, "ready")
    ]
    assert client.get("/documents", headers=bob).json() == []


def test_anonymous_caller_cannot_upload_or_list(client: TestClient, make_pdf) -> None:
    assert _upload(client, {}, "notes.pdf", make_pdf(["Alpha"])).status_code == 401
    assert client.get("/documents").status_code == 401


def test_rejected_uploads_get_clear_messages(
    client: TestClient, session: Session, make_pdf
) -> None:
    alice = _sign_up(client, session, "alice@example.com")

    scanned = _upload(client, alice, "scan.pdf", make_pdf(["", "", "Title"]))
    too_long = _upload(client, alice, "long.pdf", make_pdf(["Page"] * (ingest.MAX_PAGES + 1)))
    too_big = _upload(client, alice, "big.pdf", make_pdf(["Page"]) + b"\n" * ingest.MAX_BYTES)
    not_pdf = _upload(client, alice, "notes.pdf", b"hello")

    assert scanned.status_code == 400
    assert "scanned" in scanned.json()["detail"]
    assert too_long.status_code == 400
    assert "150 pages" in too_long.json()["detail"]
    assert too_big.status_code == 413
    assert "10 MB" in too_big.json()["detail"]
    assert not_pdf.status_code == 400
    assert "not a readable PDF" in not_pdf.json()["detail"]
    assert client.get("/documents", headers=alice).json() == []


def test_delete_and_reorder_over_http(client: TestClient, session: Session, make_pdf) -> None:
    alice = _sign_up(client, session, "alice@example.com")
    bob = _sign_up(client, session, "bob@example.com")
    ids = [_upload(client, alice, n, make_pdf(["Alpha"])).json()["id"] for n in ("a.pdf", "b.pdf")]

    reordered = client.put(
        "/documents/order", json={"document_ids": [ids[1], ids[0]]}, headers=alice
    )

    assert reordered.status_code == 200
    positions = {d["id"]: d["position"] for d in reordered.json()}
    assert positions[ids[1]] < positions[ids[0]]
    assert (
        client.put("/documents/order", json={"document_ids": ids}, headers=bob).status_code == 404
    )
    assert client.delete(f"/documents/{ids[0]}", headers=bob).status_code == 404
    assert client.delete(f"/documents/{ids[0]}", headers=alice).status_code == 204
    assert [d["id"] for d in client.get("/documents", headers=alice).json()] == [ids[1]]
