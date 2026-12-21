# backend/tests/test_phase6_reliability.py
"""Regression tests for planning API provider failures."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(
    bind=TEST_ENGINE,
    autoflush=False,
    expire_on_commit=False,
)


@pytest.fixture()
def client():
    Base.metadata.create_all(bind=TEST_ENGINE)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=TEST_ENGINE)


def register_and_login(client: TestClient) -> dict[str, str]:
    email = "phase6-reliability@example.com"
    password = "StrongTestPassword123!"

    registration = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password},
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    assert login.status_code == 200

    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_gemini_permission_error_returns_503_and_persists_failure(
    client,
    monkeypatch,
):
    from app.api import planning

    def denied_provider():
        raise planning.GooglePermissionDeniedError("Project access denied.")

    monkeypatch.setattr(
        planning,
        "get_travel_agent_provider",
        denied_provider,
    )

    headers = register_and_login(client)

    trip_response = client.post(
        "/api/v1/trips",
        headers=headers,
        json={
            "title": "Reliability test trip",
            "destination": "Ella",
            "start_date": "2027-01-15",
            "end_date": "2027-01-16",
            "budget_usd": 200,
            "travelers": 2,
        },
    )
    assert trip_response.status_code == 201

    trip_id = trip_response.json()["id"]

    response = client.post(
        f"/api/v1/trips/{trip_id}/plans",
        headers=headers,
        json={},
    )

    assert response.status_code == 503
    assert "Google AI Studio billing" in response.json()["detail"]

    history = client.get(
        f"/api/v1/trips/{trip_id}/plans",
        headers=headers,
    )

    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["status"] == "failed"
    assert "Gemini API access is unavailable" in (history.json()[0]["error_message"])
