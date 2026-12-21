# backend/tests/test_phase2_api.py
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


def register_and_login(client: TestClient, email: str):
    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongTestPassword123!",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        data={
            "username": email,
            "password": "StrongTestPassword123!",
        },
    )
    assert login.status_code == 200

    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_register_and_login(client: TestClient):
    headers = register_and_login(client, "traveller@example.com")

    response = client.get("/api/v1/auth/me", headers=headers)

    assert response.status_code == 200
    assert response.json()["email"] == "traveller@example.com"
    assert "hashed_password" not in response.json()


def test_duplicate_registration_is_rejected(client: TestClient):
    payload = {
        "email": "duplicate@example.com",
        "password": "StrongTestPassword123!",
    }

    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    assert client.post("/api/v1/auth/register", json=payload).status_code == 409


def test_invalid_login_is_rejected(client: TestClient):
    register_and_login(client, "login@example.com")

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "login@example.com",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_profile_can_be_created_and_updated(client: TestClient):
    headers = register_and_login(client, "profile@example.com")

    response = client.patch(
        "/api/v1/users/me/profile",
        headers=headers,
        json={
            "full_name": "Test Traveller",
            "home_city": "Colombo",
            "preferred_currency": "lkr",
        },
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "Test Traveller"
    assert response.json()["preferred_currency"] == "LKR"


def test_trip_crud_and_owner_isolation(client: TestClient):
    owner_headers = register_and_login(client, "owner@example.com")
    other_headers = register_and_login(client, "other@example.com")

    create_response = client.post(
        "/api/v1/trips",
        headers=owner_headers,
        json={
            "title": "Sri Lanka Discovery",
            "destination": "Kandy",
            "budget_usd": 500,
            "travelers": 2,
        },
    )

    assert create_response.status_code == 201
    trip_id = create_response.json()["id"]

    assert (
        client.get(
            "/api/v1/trips",
            headers=owner_headers,
        ).status_code
        == 200
    )

    assert (
        client.get(
            f"/api/v1/trips/{trip_id}",
            headers=other_headers,
        ).status_code
        == 404
    )

    update_response = client.patch(
        f"/api/v1/trips/{trip_id}",
        headers=owner_headers,
        json={"destination": "Ella"},
    )

    assert update_response.status_code == 200
    assert update_response.json()["destination"] == "Ella"

    delete_response = client.delete(
        f"/api/v1/trips/{trip_id}",
        headers=owner_headers,
    )

    assert delete_response.status_code == 204

    assert (
        client.get(
            f"/api/v1/trips/{trip_id}",
            headers=owner_headers,
        ).status_code
        == 404
    )


def test_protected_routes_reject_missing_token(client: TestClient):
    assert client.get("/api/v1/users/me").status_code == 401
    assert client.get("/api/v1/trips").status_code == 401


def test_trip_date_validation(client: TestClient):
    headers = register_and_login(client, "dates@example.com")

    response = client.post(
        "/api/v1/trips",
        headers=headers,
        json={
            "title": "Invalid dates",
            "destination": "Galle",
            "start_date": "2027-05-10",
            "end_date": "2027-05-01",
        },
    )

    assert response.status_code == 422
