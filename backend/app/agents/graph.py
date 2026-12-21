# backend/app/agents/graph.py
import re
import unicodedata
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agents.provider import TravelAgentProvider
from app.agents.schemas import BudgetAnalysis, PlanReview
from app.agents.state import TravelPlanningState


def _budget_analysis(context: dict[str, Any], draft: Any) -> BudgetAnalysis:
    total = round(sum(item.estimated_cost_usd for item in draft.items), 2)
    budget_value = context.get("budget_usd")
    budget = float(budget_value) if budget_value is not None else None
    traveller_value = context.get("travelers", context.get("travellers", 1))
    travellers = max(int(traveller_value), 1)

    return BudgetAnalysis(
        items=draft.items,
        estimated_total_usd=total,
        budget_usd=budget,
        remaining_budget_usd=round(budget - total, 2) if budget is not None else None,
        within_budget=(total <= budget) if budget is not None else None,
        estimated_cost_per_traveller_usd=round(total / travellers, 2),
        assumptions=draft.assumptions,
        savings_tips=draft.savings_tips,
    )


def _normalize_place_name(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return re.sub(r"[^\\w]+", " ", normalized).strip()


def _attach_place_coordinates(itinerary: Any, intelligence: dict[str, Any]):
    places = intelligence.get("places")
    if not isinstance(places, list):
        return itinerary

    indexed_places: dict[str, list[dict[str, Any]]] = {}

    for place in places:
        if not isinstance(place, dict):
            continue

        name = _normalize_place_name(place.get("name"))
        if not name:
            continue

        indexed_places.setdefault(name, []).append(place)

    updated_days = []

    for day in itinerary.days:
        updated_activities = []

        for activity in day.activities:
            matches = indexed_places.get(
                _normalize_place_name(activity.location), []
            )

            if len(matches) != 1:
                updated_activities.append(activity)
                continue

            place = matches[0]

            try:
                latitude = float(place["latitude"])
                longitude = float(place["longitude"])
            except (KeyError, TypeError, ValueError):
                updated_activities.append(activity)
                continue

            if (
                not (-90 <= latitude <= 90)
                or not (-180 <= longitude <= 180)
            ):
                updated_activities.append(activity)
                continue

            updated_activities.append(
                activity.model_copy(
                    update={
                        "latitude": latitude,
                        "longitude": longitude,
                    }
                )
            )

        updated_days.append(
            day.model_copy(update={"activities": updated_activities})
        )

    return itinerary.model_copy(update={"days": updated_days})


def build_travel_graph(agents: TravelAgentProvider):
    """Build the multi-agent workflow; provider injection keeps it testable."""

    def destination_research_node(state: TravelPlanningState) -> dict[str, Any]:
        research_method = getattr(
            agents, "research_destination_with_intelligence", None
        )

        if callable(research_method):
            research, intelligence = research_method(state["context"])
        else:
            research = agents.research_destination(state["context"])
            intelligence = {}

        return {
            "destination_research": research,
            "live_destination_intelligence": intelligence,
        }

    def budget_agent_node(state: TravelPlanningState) -> dict[str, Any]:
        draft = agents.estimate_budget(state["context"])
        return {"budget_analysis": _budget_analysis(state["context"], draft)}

    def itinerary_agent_node(state: TravelPlanningState) -> dict[str, Any]:
        context = dict(state["context"])
        context["destination_research"] = state["destination_research"].model_dump(mode="json")
        context["budget_analysis"] = state["budget_analysis"].model_dump(mode="json")

        if state.get("validation") is not None:
            context["validation_feedback"] = state["validation"].model_dump(mode="json")

        itinerary = agents.create_itinerary(context)
        intelligence = state.get("live_destination_intelligence") or {}
        itinerary = _attach_place_coordinates(itinerary, intelligence)

        next_count = state.get("refinement_count", 0)
        if state.get("itinerary") is not None:
            next_count += 1

        return {
            "itinerary": itinerary,
            "refinement_count": next_count,
        }

    def validation_node(state: TravelPlanningState) -> dict[str, Any]:
        context = {
            "traveller_request": state["context"],
            "destination_research": state["destination_research"].model_dump(mode="json"),
            "budget_analysis": state["budget_analysis"].model_dump(mode="json"),
            "itinerary": state["itinerary"].model_dump(mode="json"),
        }
        review = agents.validate_plan(context)
        issues = list(review.issues)

        expected_days = int(state["context"]["duration_days"])
        actual_days = len(state["itinerary"].days)
        if actual_days != expected_days:
            issues.append(
                f"The itinerary contains {actual_days} days but the request requires "
                f"{expected_days} days."
            )

        budget = state["budget_analysis"]
        if budget.within_budget is False:
            issues.append("The estimated total exceeds the traveller's stated budget.")

        unique_issues = list(dict.fromkeys(issues))
        needs_refinement = review.needs_refinement or bool(unique_issues)

        normalized_review = PlanReview(
            is_valid=review.is_valid and not unique_issues,
            needs_refinement=needs_refinement,
            issues=unique_issues,
            recommendations=review.recommendations,
            review_summary=review.review_summary,
        )
        return {"validation": normalized_review}

    def route_after_validation(state: TravelPlanningState) -> str:
        review = state["validation"]
        if review.needs_refinement and state.get("refinement_count", 0) < 1:
            return "refine"
        return "finish"

    workflow = StateGraph(TravelPlanningState)
    workflow.add_node("destination_research", destination_research_node)
    workflow.add_node("budget_analysis", budget_agent_node)
    workflow.add_node("itinerary", itinerary_agent_node)
    workflow.add_node("validation", validation_node)

    workflow.add_edge(START, "destination_research")
    workflow.add_edge(START, "budget_analysis")
    workflow.add_edge(["destination_research", "budget_analysis"], "itinerary")
    workflow.add_edge("itinerary", "validation")
    workflow.add_conditional_edges(
        "validation",
        route_after_validation,
        {
            "refine": "itinerary",
            "finish": END,
        },
    )

    return workflow.compile()
