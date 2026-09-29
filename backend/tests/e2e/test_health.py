from collections.abc import Iterator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.main import app


def test_health_reports_api_and_database_ok() -> None:
    engine = create_engine("sqlite://")

    def override_get_db_session() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    previous_override = app.dependency_overrides.get(get_db_session)
    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(app) as client:
            response = client.get(
                "/health",
                headers={"Origin": "http://127.0.0.1:5173"},
            )
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_db_session, None)
        else:
            app.dependency_overrides[get_db_session] = previous_override
        engine.dispose()

    assert response.status_code == 200
    assert response.json() == {"api": "ok", "database": "ok"}
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
