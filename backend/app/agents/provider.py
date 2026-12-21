import json
import time
from typing import Any, Literal, Protocol, TypeVar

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

    def _invoke_with_retry(self, operation: Any) -> Any:
        """Retry temporary Gemini availability and rate-limit failures."""
        for attempt in range(3):
            try:
                return operation()
            except Exception as exc:
                message = str(exc).upper()
                status_code = getattr(exc, "status_code", None)

                transient = (
                    status_code in (429, 500, 502, 503, 504)
                    or any(
                        marker in message
                        for marker in (
                            "429",
                            "500 INTERNAL",
                            "502",
                            "503",
                            "504",
                            "RESOURCE_EXHAUSTED",
                            "UNAVAILABLE",
                        )
                    )
                )

                if not transient or attempt == 2:
                    raise

                delay = 2 ** (attempt + 1)
                print(
                    f"Temporary Gemini error. "
                    f"Retrying in {delay} seconds "
                    f"(attempt {attempt + 2}/3)..."
                )
                time.sleep(delay)

        raise RuntimeError("Gemini retry attempts exhausted.")

    @staticmethod
    def _build_gemini_schema(schema: type[OutputModel]) -> dict[str, Any]:
        """Build a Gemini-compatible schema without removing actual properties."""
        unsupported_constraints = {
            "default",
            "minLength",
            "maxLength",
            "minItems",
            "maxItems",
            "minimum",
            "maximum",
        }

        def simplify(value: Any) -> Any:
            if isinstance(value, dict):
                result: dict[str, Any] = {}

                for key, item in value.items():
                    if key in unsupported_constraints:
                        continue

                    # Property names are data, not JSON Schema keywords.
                    # In particular, preserve properties named "title".
                    if key == "properties" and isinstance(item, dict):
                        result[key] = {
                            property_name: simplify(property_schema)
                            for property_name, property_schema in item.items()
                        }
                    else:
                        result[key] = simplify(item)

                return result

            if isinstance(value, list):
                return [simplify(item) for item in value]

            return value

        return simplify(schema.model_json_schema())

    def _invoke(
        self,
        schema: type[OutputModel],
        system_prompt: str,
        context: dict[str, Any],
        method: Literal["function_calling", "json_mode"] = "function_calling",
    ) -> OutputModel:
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(
                content=json.dumps(
                    context,
                    ensure_ascii=False,
                    default=str,
                )
            ),
        ]

        if method == "json_mode":
            schema_description = json.dumps(
                schema.model_json_schema(),
                ensure_ascii=False,
            )

            messages.append(
                HumanMessage(
                    content=(
                        "Return exactly one valid JSON object matching this "
                        "data model. Do not use Markdown code fences. "
                        "Do not include explanations before or after the JSON. "
                        "Use all required fields and the correct data types.\n\n"
                        "Required JSON data model:\n"
                        f"{schema_description}"
                    )
                )
            )

            response = self._invoke_with_retry(lambda: self._model.invoke(messages))
            content = response.content

            if isinstance(content, list):
                content = "\n".join(
                    str(block.get("text", ""))
                    for block in content
                    if isinstance(block, dict) and block.get("type") == "text"
                )

            if not isinstance(content, str) or not content.strip():
                raise ValueError(
                    f"Gemini returned empty JSON content for {schema.__name__}."
                )

            cleaned = content.strip()

            if cleaned.startswith("```"):
                cleaned = cleaned.removeprefix("```json").removeprefix("```")
                cleaned = cleaned.removesuffix("```").strip()

            try:
                parsed = json.loads(cleaned)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Gemini returned invalid JSON for {schema.__name__}: "
                    f"{cleaned[:1000]}"
                ) from exc

            return schema.model_validate(parsed)

        generation_schema: Any = schema

        if schema is ItineraryDraft:
            generation_schema = self._build_gemini_schema(schema)

        structured_model = self._model.with_structured_output(
            generation_schema
        )
        result = self._invoke_with_retry(lambda: structured_model.invoke(messages))

        if isinstance(result, schema):
            return result

        return schema.model_validate(result)

    def research_destination_with_intelligence(
        self,
        context: dict[str, Any],
    ) -> tuple[DestinationResearch, dict[str, Any]]:
        research_context = dict(context)

        destination = str(
            research_context.get("destination")
            or research_context.get("destination_name")
            or ""
        ).strip()

        if destination:
            intelligence = self.intelligence.collect_destination_context(destination)
        else:
            intelligence = {
                "location": None,
                "places": None,
                "weather": None,
                "sources": {"nominatim": "not_requested"},
            }

        research_context["live_destination_intelligence"] = intelligence

        research = self._invoke(
            DestinationResearch,
            DESTINATION_RESEARCH_PROMPT,
            research_context,
        )
        return research, intelligence

    def research_destination(
        self,
        context: dict[str, Any],
    ) -> DestinationResearch:
        research, _ = self.research_destination_with_intelligence(context)
        return research

    def estimate_budget(
        self,
        context: dict[str, Any],
    ) -> BudgetEstimateDraft:
        return self._invoke(
            BudgetEstimateDraft,
            BUDGET_ESTIMATE_PROMPT,
            context,
        )

    def create_itinerary(
        self,
        context: dict[str, Any],
    ) -> ItineraryDraft:
        return self._invoke(
            ItineraryDraft,
            ITINERARY_PLANNING_PROMPT,
            context,
        )

    def validate_plan(
        self,
        context: dict[str, Any],
    ) -> PlanReview:
        return self._invoke(
            PlanReview,
            PLAN_VALIDATION_PROMPT,
            context,
        )


def get_travel_agent_provider() -> GeminiTravelAgentProvider:
    return GeminiTravelAgentProvider()
