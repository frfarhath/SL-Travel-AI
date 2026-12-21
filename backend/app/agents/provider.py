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
from app.prompts.travel_agents import (
    BUDGET_ESTIMATE_PROMPT,
    DESTINATION_RESEARCH_PROMPT,
    ITINERARY_PLANNING_PROMPT,
    PLAN_VALIDATION_PROMPT,
)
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
            DESTINATION_RESEARCH_PROMPT,
            research_context,
        )

    def estimate_budget(self, context: dict[str, Any]) -> BudgetEstimateDraft:
        return self._invoke(
            BudgetEstimateDraft,
            BUDGET_ESTIMATE_PROMPT,
            context,
        )

    def create_itinerary(self, context: dict[str, Any]) -> ItineraryDraft:
        return self._invoke(
            ItineraryDraft,
            ITINERARY_PLANNING_PROMPT,
            context,
        )

    def validate_plan(self, context: dict[str, Any]) -> PlanReview:
        return self._invoke(
            PlanReview,
            PLAN_VALIDATION_PROMPT,
            context,
        )


def get_travel_agent_provider() -> GeminiTravelAgentProvider:
    return GeminiTravelAgentProvider()
