from uuid import UUID

import pytest

from app.core.config import settings
from app.observability import langsmith as observability


class FakeClient:
    instances = []
    fail_create = False
    fail_update = False

    def __init__(self, **kwargs):
        self.init_kwargs = kwargs
        self.created = []
        self.updated = []
        FakeClient.instances.append(self)

    def create_run(self, **kwargs):
        if FakeClient.fail_create:
            raise RuntimeError("sensitive exception message")
        self.created.append(kwargs)

    def update_run(self, run_id, **kwargs):
        if FakeClient.fail_update:
            raise RuntimeError("sensitive exception message")
        self.updated.append((run_id, kwargs))


@pytest.fixture(autouse=True)
def configure_tracing(monkeypatch):
    FakeClient.instances = []
    FakeClient.fail_create = False
    FakeClient.fail_update = False

    monkeypatch.setattr(observability, "Client", FakeClient)
    monkeypatch.setattr(settings, "islandpath_langsmith_enabled", True)
    monkeypatch.setattr(settings, "environment", "development")
    monkeypatch.setattr(settings, "langsmith_api_key", "test-key")
    monkeypatch.setattr(
        settings,
        "langsmith_endpoint",
        "https://api.smith.langchain.com",
    )
    monkeypatch.setattr(
        settings,
        "langsmith_project",
        "islandpath-test",
    )


def test_trace_inputs_exclude_private_trip_context():
    context = {
        "destination": "Ella",
        "duration_days": 3,
        "travellers": 2,
        "trip_title": "Private trip title",
        "traveller_name": "Private name",
        "trip_notes": "Private notes",
        "dietary_requirements": "Private dietary data",
        "special_requests": "Private requests",
        "budget_usd": 500,
    }

    trace = observability.start_travel_trace(context)

    assert trace is not None
    assert len(FakeClient.instances) == 1

    inputs = FakeClient.instances[0].created[0]["inputs"]

    assert inputs == {
        "workflow": "travel_planning",
        "destination_present": True,
        "duration_days": 3,
        "traveller_count": 2,
        "agent_count": 4,
    }

    serialized = str(inputs)
    for private_value in (
        "Ella",
        "Private trip title",
        "Private name",
        "Private notes",
        "Private dietary data",
        "Private requests",
        "500",
    ):
        assert private_value not in serialized


def test_tracing_disabled_returns_none(monkeypatch):
    monkeypatch.setattr(settings, "islandpath_langsmith_enabled", False)

    assert observability.start_travel_trace({}) is None
    assert FakeClient.instances == []


@pytest.mark.parametrize("environment", ["test", "testing"])
def test_tracing_disabled_in_test_environment(monkeypatch, environment):
    monkeypatch.setattr(settings, "environment", environment)

    assert observability.start_travel_trace({}) is None
    assert FakeClient.instances == []


def test_successful_trace_contains_only_approved_metadata():
    trace = observability.start_travel_trace(
        {
            "destination": "Ella",
            "duration_days": 3,
            "travellers": 2,
        }
    )

    assert trace is not None
    assert isinstance(trace.run_id, UUID)

    client = FakeClient.instances[0]
    created = client.created[0]

    assert created["run_type"] == "chain"
    assert created["project_name"] == "islandpath-test"
    assert created["tags"] == ["travel-planning", "metadata-only"]
    assert created["extra"]["metadata"]["privacy"] == "metadata_only"

    observability.finish_travel_trace(
        trace,
        status="completed",
        completed_agent_count=4,
        refinement_passes=1,
        model_name="gemini-3.5-flash-lite",
    )

    run_id, update = client.updated[0]

    assert run_id == trace.run_id
    assert update["outputs"] == {
        "status": "completed",
        "completed_agent_count": 4,
        "refinement_passes": 1,
        "progress_percent": 100,
        "model_name": "gemini-3.5-flash-lite",
    }


def test_trace_creation_failure_does_not_raise(caplog):
    FakeClient.fail_create = True

    trace = observability.start_travel_trace(
        {"destination": "Private destination"}
    )

    assert trace is None
    assert "RuntimeError" in caplog.text
    assert "sensitive exception message" not in caplog.text
    assert "Private destination" not in caplog.text


def test_trace_update_failure_does_not_raise(caplog):
    trace = observability.start_travel_trace({})
    assert trace is not None

    FakeClient.fail_update = True

    observability.finish_travel_trace(
        trace,
        status="failed",
        error_type="RuntimeError",
    )

    assert "RuntimeError" in caplog.text
    assert "sensitive exception message" not in caplog.text


def test_missing_api_key_disables_tracing(monkeypatch):
    monkeypatch.setattr(settings, "langsmith_api_key", "  ")

    assert observability.start_travel_trace({}) is None
    assert FakeClient.instances == []
