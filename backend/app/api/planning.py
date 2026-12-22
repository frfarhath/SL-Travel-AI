# backend/app/api/planning.py
import logging
from typing import Any

from fastapi import APIRouter, HTTPException, status
from langchain_google_genai.chat_models import GoogleAPIError, GooglePermissionDeniedError
from sqlalchemy import select

from app.agents.graph import build_travel_graph
from app.agents.provider import (
    ProviderNotConfiguredError,
    get_travel_agent_provider,
)
from app.agents.schemas import (
    BudgetAnalysis,
    DestinationResearch,
    ItineraryDraft,
    PlanReview,
)
from app.core.dependencies import CurrentUser, DatabaseSession
from app.models import TravelPlan, Trip, UserProfile, utc_now
from app.observability.langsmith import (
    finish_travel_trace,
    start_travel_trace,
)
from app.schemas import TravelPlanRequest, TravelPlanResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/trips", tags=["Travel Planning"])


def _get_owned_trip(db: DatabaseSession, trip_id: int, user_id: int) -> Trip:
    trip = db.scalar(select(Trip).where(Trip.id == trip_id, Trip.user_id == user_id))
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found.")
    return trip


def _build_context(
    trip: Trip,
    profile: UserProfile | None,
    payload: TravelPlanRequest,
) -> dict[str, Any]:
    if trip.start_date is not None and trip.end_date is not None:
        duration_days = (trip.end_date - trip.start_date).days + 1
        duration_assumption = None
    elif payload.duration_days is not None:
        duration_days = payload.duration_days
        duration_assumption = "Duration supplied when the trip dates were not available."
    else:
        duration_days = 3
        duration_assumption = (
            "A three-day duration was assumed because no trip dates or duration were supplied."
        )

    if duration_days < 1 or duration_days > 31:
        raise HTTPException(
            status_code=422,
            detail="Travel planning supports trips between 1 and 31 days.",
        )

    return {
        "destination": trip.destination,
        "trip_title": trip.title,
        "start_date": trip.start_date.isoformat() if trip.start_date else None,
        "end_date": trip.end_date.isoformat() if trip.end_date else None,
        "duration_days": duration_days,
        "duration_assumption": duration_assumption,
        "budget_usd": trip.budget_usd,
        "travellers": trip.travelers,
        "trip_notes": trip.notes,
        "traveller_name": profile.full_name if profile else None,
        "home_city": profile.home_city if profile else None,
        "preferred_currency": profile.preferred_currency if profile else "USD",
        "travel_style": payload.travel_style
        or (profile.travel_style if profile else None)
        or "not specified",
        "interests": payload.interests,
        "pace": payload.pace,
        "accommodation_preference": payload.accommodation_preference,
        "transport_preference": payload.transport_preference,
        "dietary_requirements": payload.dietary_requirements,
        "accessibility_requirements": payload.accessibility_requirements,
        "special_requests": payload.special_requests,
        "planning_scope": (
            "Indicative planning using traveller preferences and general knowledge, "
            "supplemented by live destination intelligence when external sources respond. "
            "Unavailable sources must be treated as unknown, never as verified facts."
        ),
    }


def _build_final_plan(state: dict[str, Any]) -> dict[str, Any]:
    research: DestinationResearch = state["destination_research"]
    budget: BudgetAnalysis = state["budget_analysis"]
    itinerary: ItineraryDraft = state["itinerary"]
    validation: PlanReview = state["validation"]

    return {
        "title": itinerary.title,
        "overview": itinerary.summary,
        "destination_research": research.model_dump(mode="json"),
        "budget_analysis": budget.model_dump(mode="json"),
        "itinerary": itinerary.model_dump(mode="json"),
        "validation": validation.model_dump(mode="json"),
        "practical_tips": itinerary.practical_tips,
        "assumptions": list(
            dict.fromkeys(
                itinerary.assumptions
                + budget.assumptions
                + (
                    [state["context"]["duration_assumption"]]
                    if state["context"].get("duration_assumption")
                    else []
                )
            )
        ),
        "data_limitations": research.limitations
        + [
            "All prices are indicative estimates, not live supplier quotes.",
            "Live destination places and forecast data are included only when their external "
            "sources respond successfully. Live prices, opening hours, transport schedules, "
            "booking availability, and road conditions are not verified.",
        ],
        "refinement_passes": state.get("refinement_count", 0),
    }


@router.post(
    "/{trip_id}/plans",
    response_model=TravelPlanResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_travel_plan(
    trip_id: int,
    payload: TravelPlanRequest,
    user: CurrentUser,
    db: DatabaseSession,
):
    trip = _get_owned_trip(db, trip_id, user.id)
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    context = _build_context(trip, profile, payload)

    plan = TravelPlan(
        trip_id=trip.id,
        status="running",
        request_data=payload.model_dump(mode="json"),
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)

    trace = start_travel_trace(context)

    try:
        provider = get_travel_agent_provider()
        graph = build_travel_graph(provider)
        initial_state = {
            "context": context,
            "refinement_count": 0,
        }
        state = dict(initial_state)

        progress_labels = {
            "destination_research": "Destination research",
            "budget_analysis": "Budget analysis",
            "itinerary": "Itinerary generation",
            "validation": "Plan validation",
        }
        completed_nodes: set[str] = set()

        def persist_progress(
            percent: int,
            stage: str,
            message: str,
            completed_stages: list[str],
        ) -> None:
            request_data = dict(plan.request_data or {})
            previous = request_data.get("progress")
            previous_percent = (
                int(previous.get("percent", 0))
                if isinstance(previous, dict)
                else 0
            )

            request_data["progress"] = {
                "percent": max(previous_percent, percent),
                "stage": stage,
                "message": message,
                "completed_stages": completed_stages,
                "updated_at": utc_now().isoformat(),
            }
            plan.request_data = request_data
            db.commit()

        stream_method = getattr(graph, "stream", None)

        if callable(stream_method):
            for event in stream_method(initial_state, stream_mode="updates"):
                if not isinstance(event, dict):
                    continue

                for node_name, node_update in event.items():
                    if node_name not in progress_labels:
                        continue
                    if not isinstance(node_update, dict):
                        continue

                    state.update(node_update)
                    completed_nodes.add(node_name)

                    validation_result = state.get("validation")
                    needs_refinement = (
                        getattr(validation_result, "needs_refinement", False)
                        if validation_result is not None
                        else False
                    )

                    completed_stages = [
                        progress_labels[name]
                        for name in (
                            "destination_research",
                            "budget_analysis",
                            "itinerary",
                        )
                        if name in completed_nodes
                    ]

                    if (
                        validation_result is not None
                        and not needs_refinement
                    ):
                        completed_stages.append("Plan validation")

                    percent = (
                        (20 if "destination_research" in completed_nodes else 0)
                        + (20 if "budget_analysis" in completed_nodes else 0)
                        + (30 if "itinerary" in completed_nodes else 0)
                        + (
                            30
                            if validation_result is not None and not needs_refinement
                            else 0
                        )
                    )

                    if needs_refinement:
                        stage = "refining"
                        message = (
                            "The validation agent requested an itinerary refinement."
                        )
                        percent = max(percent, 80)
                    elif node_name == "destination_research":
                        stage = "research"
                        message = "Destination research completed."
                    elif node_name == "budget_analysis":
                        stage = "budget"
                        message = "Budget analysis completed."
                    elif node_name == "itinerary":
                        stage = "itinerary"
                        message = "The itinerary has been generated."
                    else:
                        stage = "validation"
                        message = "The itinerary passed validation."

                    if (
                        validation_result is not None
                        and not needs_refinement
                        and len(completed_nodes) >= 4
                    ):
                        percent = 100
                        stage = "completed"
                        message = "Travel plan validation completed."

                    persist_progress(
                        percent,
                        stage,
                        message,
                        completed_stages,
                    )
        else:
            # Compatibility with existing graph test doubles.
            state = graph.invoke(initial_state)
            persist_progress(
                100,
                "completed",
                "Travel plan generation completed.",
                [
                    "Destination research",
                    "Budget analysis",
                    "Itinerary generation",
                    "Plan validation",
                ],
            )

        plan.destination_research = state["destination_research"].model_dump(mode="json")
        plan.budget_analysis = state["budget_analysis"].model_dump(mode="json")
        plan.itinerary = state["itinerary"].model_dump(mode="json")
        plan.validation = state["validation"].model_dump(mode="json")
        plan.final_plan = _build_final_plan(state)
        plan.model_name = provider.model_name
        plan.status = "completed"
        plan.completed_at = utc_now()
        plan.error_message = None
        db.commit()
        db.refresh(plan)
        finish_travel_trace(
            trace,
            status="completed",
            completed_agent_count=sum(
                key in state
                for key in (
                    "destination_research",
                    "budget_analysis",
                    "itinerary",
                    "validation",
                )
            ),
            refinement_passes=state.get("refinement_count", 0),
            model_name=provider.model_name,
        )
        return plan

    except ProviderNotConfiguredError:
        finish_travel_trace(
            trace, status="failed", error_type="ProviderNotConfiguredError"
        )
        db.rollback()
        failed_plan = db.get(TravelPlan, plan.id)
        if failed_plan is not None:
            failed_plan.status = "failed"
            failed_plan.error_message = "AI planning is not configured."
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI planning is not configured. Add GEMINI_API_KEY to backend/.env.",
        ) from None

    except GooglePermissionDeniedError:
        finish_travel_trace(
            trace, status="failed", error_type="GooglePermissionDeniedError"
        )
        logger.exception("Gemini API access denied for plan_id=%s", plan.id)
        db.rollback()
        failed_plan = db.get(TravelPlan, plan.id)
        if failed_plan is not None:
            failed_plan.status = "failed"
            failed_plan.error_message = (
                "Gemini API access is unavailable. Check the Google AI Studio "
                "project billing and API permissions."
            )
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Gemini API access is unavailable for the configured Google project. "
                "Check Google AI Studio billing and API permissions."
            ),
        ) from None

    except GoogleAPIError as exc:
        finish_travel_trace(
            trace, status="failed", error_type=type(exc).__name__
        )
        error_code = getattr(exc, "code", None)
        temporary_codes = {429, 500, 502, 503, 504}
        is_temporary = error_code in temporary_codes

        if is_temporary:
            logger.warning(
                "Gemini temporarily unavailable (HTTP %s) for plan_id=%s",
                error_code,
                plan.id,
            )
            user_message = (
                "Gemini is temporarily unavailable or experiencing high demand. "
                "Please wait a moment and try generating your itinerary again."
            )
            stored_message = "Gemini is temporarily unavailable. Please try again shortly."
            response_status = status.HTTP_503_SERVICE_UNAVAILABLE
        else:
            logger.warning(
                "Gemini API request failed (HTTP %s) for plan_id=%s",
                error_code,
                plan.id,
            )
            user_message = (
                "The Gemini AI service could not process the planning request. "
                "Please try again later."
            )
            stored_message = "The Gemini API request failed."
            response_status = status.HTTP_502_BAD_GATEWAY

        db.rollback()
        failed_plan = db.get(TravelPlan, plan.id)
        if failed_plan is not None:
            failed_plan.status = "failed"
            failed_plan.error_message = stored_message
            db.commit()

        raise HTTPException(
            status_code=response_status,
            detail=user_message,
        ) from None

    except Exception as exc:
        finish_travel_trace(
            trace, status="failed", error_type=type(exc).__name__
        )
        logger.exception("Travel planning workflow failed for plan_id=%s", plan.id)
        db.rollback()
        failed_plan = db.get(TravelPlan, plan.id)
        if failed_plan is not None:
            failed_plan.status = "failed"
            failed_plan.error_message = "The travel plan could not be generated. Please try again."
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI travel-planning service could not complete this request.",
        ) from None


@router.get(
    "/{trip_id}/plans",
    response_model=list[TravelPlanResponse],
)
def list_travel_plans(
    trip_id: int,
    user: CurrentUser,
    db: DatabaseSession,
):
    _get_owned_trip(db, trip_id, user.id)
    return db.scalars(
        select(TravelPlan)
        .where(TravelPlan.trip_id == trip_id)
        .order_by(TravelPlan.created_at.desc())
    ).all()


@router.get(
    "/{trip_id}/plans/{plan_id}",
    response_model=TravelPlanResponse,
)
def get_travel_plan(
    trip_id: int,
    plan_id: int,
    user: CurrentUser,
    db: DatabaseSession,
):
    _get_owned_trip(db, trip_id, user.id)
    plan = db.scalar(
        select(TravelPlan).where(
            TravelPlan.id == plan_id,
            TravelPlan.trip_id == trip_id,
        )
    )
    if plan is None:
        raise HTTPException(status_code=404, detail="Travel plan not found.")
    return plan
