"""Privacy-conscious, best-effort LangSmith workflow tracing."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from langsmith import Client

from app.core.config import settings


@dataclass(frozen=True)
class TravelTrace:
    client: Client
    run_id: UUID


def start_travel_trace(context: dict[str, Any]) -> TravelTrace | None:
    """Create a root trace containing only approved, non-sensitive metadata."""
    if (
        not settings.islandpath_langsmith_enabled
        or settings.environment.strip().lower() in {"test", "testing"}
        or not settings.langsmith_api_key.strip()
    ):
        return None

    inputs = {
        "workflow": "travel_planning",
        "destination_present": bool(context.get("destination")),
        "duration_days": context.get("duration_days"),
        "traveller_count": context.get("travellers"),
        "agent_count": 4,
    }

    try:
        client = Client(
            api_url=settings.langsmith_endpoint,
            api_key=settings.langsmith_api_key,
        )
        run_id = uuid4()
        client.create_run(
            name="IslandPath Travel Planning Workflow",
            inputs=inputs,
            run_type="chain",
            project_name=settings.langsmith_project,
            id=run_id,
            start_time=datetime.now(UTC),
            tags=["travel-planning", "metadata-only"],
            extra={
                "metadata": {
                    "privacy": "metadata_only",
                    "framework": "langgraph",
                    "agent_count": 4,
                }
            },
        )
        return TravelTrace(client=client, run_id=run_id)
    except Exception as exc:
        # Never log exception messages; they may contain request data.
        import logging

        logging.getLogger(__name__).warning(
            "LangSmith trace creation unavailable (%s)", type(exc).__name__
        )
        return None


def finish_travel_trace(
    trace: TravelTrace | None,
    *,
    status: str,
    completed_agent_count: int = 0,
    refinement_passes: int = 0,
    model_name: str | None = None,
    error_type: str | None = None,
) -> None:
    """Finish a trace using only status and aggregate workflow metadata."""
    if trace is None:
        return

    outputs: dict[str, Any] = {
        "status": status,
        "completed_agent_count": completed_agent_count,
        "refinement_passes": refinement_passes,
        "progress_percent": 100 if status == "completed" else 0,
    }
    if model_name:
        outputs["model_name"] = model_name
    if error_type:
        outputs["error_type"] = error_type

    try:
        trace.client.update_run(
            trace.run_id,
            outputs=outputs,
            end_time=datetime.now(UTC),
            error=error_type,
        )
    except Exception as exc:
        import logging

        logging.getLogger(__name__).warning(
            "LangSmith trace update unavailable (%s)", type(exc).__name__
        )
