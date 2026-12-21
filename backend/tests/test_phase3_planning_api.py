# backend/tests/test_phase3_planning_api.py
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.agents.provider import ProviderNotConfiguredError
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
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongTestPassword123!"},
    )
    assert response.status_code == 201
    login = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "StrongTestPassword123!"},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


class FakeAgents:
    model_name = "fake-model"

    def research_destination(self, context):
        from app.agents.schemas import DestinationHighlight, DestinationResearch

        return DestinationResearch(
            destination=context["destination"],
            overview="A sample destination overview for integration testing.",
            recommended_areas=["Central area"],
            highlights=[
                DestinationHighlight(
                    name="Local attraction",
                    category="culture",
                    reason_to_visit="A suitable sample attraction for the test.",
                    suggested_duration_hours=2,
                )
            ],
        )

    def estimate_budget(self, context):
        from app.agents.schemas import BudgetEstimateDraft, BudgetLineItem

        return BudgetEstimateDraft(
            items=[
                BudgetLineItem(
                    category="food",
                    description="Meals during the trip",
                    estimated_cost_usd=50,
                    cost_basis="Total group estimate",
                )
            ]
        )

    def create_itinerary(self, context):
        from app.agents.schemas import (
            ItineraryActivity,
            ItineraryDay,
            ItineraryDraft,
        )

        return ItineraryDraft(
            title="Test plan",
            summary="A complete sample itinerary used to test API persistence.",
            days=[
                ItineraryDay(
                    day_number=day,
                    title=f"Day {day}",
                    theme="Explore",
                    activities=[
                        ItineraryActivity(
                            time_of_day="Morning",
                            title="Visit attraction",
                            location="Central area",
                            description="A sample activity for integration testing.",
                        )
                    ],
                    daily_estimated_cost_usd=10,
                )
                for day in range(1, context["duration_days"] + 1)
            ],
        )

    def validate_plan(self, context):
        from app.agents.schemas import PlanReview

        return PlanReview(
            is_valid=True,
            needs_refinement=False,
            review_summary="The sample plan passed integration-test validation.",
        )


def create_trip(client: TestClient, headers: dict):
    response = client.post(
        "/api/v1/trips",
        headers=headers,
        json={
            "title": "Kandy trip",
            "destination": "Kandy",
            "start_date": "2027-05-01",
            "end_date": "2027-05-02",
            "budget_usd": 500,
            "travelers": 2,
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_plan_generation_persistence_and_owner_isolation(client, monkeypatch):
    from app.api import planning

    monkeypatch.setattr(
        planning,
        "get_travel_agent_provider",
        lambda: FakeAgents(),
    )
    owner_headers = register_and_login(client, "plan-owner@example.com")
    other_headers = register_and_login(client, "plan-other@example.com")
    trip_id = create_trip(client, owner_headers)

    response = client.post(
        f"/api/v1/trips/{trip_id}/plans",
        headers=owner_headers,
        json={"interests": ["culture"], "pace": "moderate"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "completed"
    assert body["model_name"] == "fake-model"
    assert body["budget_analysis"]["estimated_total_usd"] == 50
    assert len(body["itinerary"]["days"]) == 2
    assert body["final_plan"]["title"] == "Test plan"

    listed = client.get(
        f"/api/v1/trips/{trip_id}/plans",
        headers=owner_headers,
    )
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    hidden = client.get(
        f"/api/v1/trips/{trip_id}/plans",
        headers=other_headers,
    )
    assert hidden.status_code == 404


def test_missing_gemini_configuration_is_reported_and_persisted(client, monkeypatch):
    from app.api import planning

    def missing_provider():
        raise ProviderNotConfiguredError("missing key")

    monkeypatch.setattr(planning, "get_travel_agent_provider", missing_provider)
    headers = register_and_login(client, "plan-missing-key@example.com")
    trip_id = create_trip(client, headers)

    response = client.post(
        f"/api/v1/trips/{trip_id}/plans",
        headers=headers,
        json={},
    )

    assert response.status_code == 503
    listed = client.get(
        f"/api/v1/trips/{trip_id}/plans",
        headers=headers,
    )
    assert listed.status_code == 200
    assert listed.json()[0]["status"] == "failed"
    assert listed.json()[0]["error_message"] == "AI planning is not configured."


def test_plan_endpoints_require_authentication(client):
    assert client.get("/api/v1/trips/1/plans").status_code == 401
    assert client.post("/api/v1/trips/1/plans", json={}).status_code == 401
