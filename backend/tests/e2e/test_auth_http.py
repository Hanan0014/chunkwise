import logging
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import accounts
from app.db.session import get_db_session
from app.main import app

PASSWORD = "correct horse battery"


@pytest.fixture
def client(engine) -> Iterator[TestClient]:
    def override_get_db_session() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_db_session, None)


def test_anonymous_call_to_a_protected_route_is_rejected(client: TestClient) -> None:
    assert client.get("/me").status_code == 401
    assert client.get("/me", headers={"Authorization": "Bearer not-a-token"}).status_code == 401


def test_sign_up_then_call_a_protected_route(client: TestClient, session: Session) -> None:
    code = accounts.create_invite(session, max_uses=1)

    response = client.post(
        "/auth/signup", json={"invite_code": code, "email": "a@example.com", "password": PASSWORD}
    )
    token = response.json()["access_token"]

    assert response.status_code == 201
    me = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json() == {"email": "a@example.com"}


def test_bad_invite_code_gets_a_clear_message(client: TestClient) -> None:
    response = client.post(
        "/auth/signup", json={"invite_code": "nope", "email": "a@example.com", "password": PASSWORD}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "This invite code is not valid."


def test_no_password_or_token_appears_in_logs(
    client: TestClient, session: Session, caplog: pytest.LogCaptureFixture
) -> None:
    code = accounts.create_invite(session, max_uses=1)
    caplog.set_level(logging.DEBUG)

    client.post(
        "/auth/signup", json={"invite_code": code, "email": "a@example.com", "password": PASSWORD}
    )
    login = client.post("/auth/login", json={"email": "a@example.com", "password": PASSWORD})
    token = login.json()["access_token"]
    client.get("/me", headers={"Authorization": f"Bearer {token}"})
    client.post("/auth/login", json={"email": "a@example.com", "password": "wrong password"})

    assert PASSWORD not in caplog.text
    assert "wrong password" not in caplog.text
    assert token not in caplog.text
