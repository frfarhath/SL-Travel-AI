# backend/app/agents/state.py
from typing import Any, TypedDict

from app.agents.schemas import (
    BudgetAnalysis,
    DestinationResearch,
    ItineraryDraft,
    PlanReview,
)


class TravelPlanningState(TypedDict, total=False):
    context: dict[str, Any]
    destination_research: DestinationResearch
    live_destination_intelligence: dict[str, Any]
    budget_analysis: BudgetAnalysis
    itinerary: ItineraryDraft
    validation: PlanReview
    refinement_count: int
