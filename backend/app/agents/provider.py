# backend/app/agents/provider.py
import json
from typing import Any, Protocol, TypeVar

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

from app.agents.schemas import (
    BudgetEstimateDraft,
    DestinationResearch,
    ItineraryDraft,
    PlanReview,
)
from app.core.config import settings
from app.services.intelligence import TravelIntelligenceService

OutputModel = TypeVar("OutputModel", bound=BaseModel)


class ProviderNotConfiguredError(RuntimeError):
    """Raised when Gemini credentials have not been configured."""


class TravelAgentProvider(Protocol):
    model_name: str

    def research_destination(self, context: dict[str, Any]) -> DestinationResearch: ...

    def estimate_budget(self, context: dict[str, Any]) -> BudgetEstimateDraft: ...

    def create_itinerary(self, context: dict[str, Any]) -> ItineraryDraft: ...

    def validate_plan(self, context: dict[str, Any]) -> PlanReview: ...


class GeminiTravelAgentProvider:
    """Four role-specific agents backed by a shared Gemini model client."""

    model_name: str

    def __init__(self) -> None:
        if not settings.gemini_api_key.strip():
            raise ProviderNotConfiguredError(
                "Gemini is not configured. Set GEMINI_API_KEY in backend/.env."
            )

        self.model_name = settings.gemini_model
        self.intelligence = TravelIntelligenceService()
        self._model = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            api_key=settings.gemini_api_key,
            temperature=settings.gemini_temperature,
            timeout=settings.gemini_timeout_seconds,
            max_retries=settings.gemini_max_retries,
        )

    def _invoke(
        self,
        schema: type[OutputModel],
        system_prompt: str,
        context: dict[str, Any],
    ) -> OutputModel:
        structured_model = self._model.with_structured_output(schema)
        result = structured_model.invoke(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=json.dumps(context, ensure_ascii=False, default=str)),
            ]
        )
        if isinstance(result, schema):
            return result
        return schema.model_validate(result)

    def research_destination(self, context: dict[str, Any]) -> DestinationResearch:
        research_context = dict(context)
        destination = str(
            research_context.get("destination") or research_context.get("destination_name") or ""
        ).strip()

        if destination:
            research_context["live_destination_intelligence"] = (
                self.intelligence.collect_destination_context(destination)
            )
        else:
            research_context["live_destination_intelligence"] = {
                "location": None,
                "places": None,
                "weather": None,
                "sources": {"nominatim": "not_requested"},
            }

        return self._invoke(
            DestinationResearch,
            """
            You are the Destination Research Agent for a Sri Lanka travel-planning system.
            Use live_destination_intelligence when available.
            Clearly distinguish verified external data from general knowledge.
            Never invent unavailable data.
            The live context includes source availability, coordinates,
            nearby places and forecast data.
            Do not claim to have checked live opening hours, current prices, availability,
            weather, road conditions, or real-time safety alerts. Do not invent citations,
            URLs, coordinates, or source checks. Recommend plausible areas and attractions,
            explain why they suit the traveller, and put uncertain or time-sensitive details
            in limitations. Be practical, balanced, and specific to Sri Lanka.
            """,
            context,
        )

    def estimate_budget(self, context: dict[str, Any]) -> BudgetEstimateDraft:
        return self._invoke(
            BudgetEstimateDraft,
            """
            You are the Travel Budget Agent. Produce realistic indicative USD estimates for
            the entire travelling group and the full trip, not per-person amounts unless
            clearly stated in cost_basis. Consider accommodation, food, local transport,
            activities, and a contingency where appropriate. Respect the supplied budget,
            duration, destination, group size, and travel style. Do not imply live supplier
            prices or booking quotes. Explain assumptions and cost basis for every item.
            """,
            context,
        )

    def create_itinerary(self, context: dict[str, Any]) -> ItineraryDraft:
        return self._invoke(
            ItineraryDraft,
            """
            You are the Itinerary Planning Agent. Create a coherent day-by-day Sri Lanka
            itinerary using the supplied destination research and budget analysis. Respect
            the number of days, traveller interests, pace, accessibility and other stated
            preferences. Avoid impossible schedules and excessive backtracking. Do not
            claim that travel times, opening hours, transport services, or availability
            have been checked live. If validation feedback is supplied, revise the plan
            directly and address each issue. Give estimated costs in USD for the whole
            travelling group and avoid double-counting costs already represented elsewhere.
            """,
            context,
        )

    def validate_plan(self, context: dict[str, Any]) -> PlanReview:
        return self._invoke(
            PlanReview,
            """
            You are the Travel Plan Validation Agent. Independently review the itinerary
            against the traveller request, destination research, budget and trip duration.
            Check feasibility, day coverage, preference alignment, budget consistency,
            excessive travel, and unsupported claims. Flag material problems and give
            actionable recommendations. Do not invent live facts. Set needs_refinement
            true only when the itinerary has material issues that another itinerary pass
            could improve.
            """,
            context,
        )


def get_travel_agent_provider() -> GeminiTravelAgentProvider:
    return GeminiTravelAgentProvider()
