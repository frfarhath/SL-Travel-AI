# backend/app/agents/schemas.py
from typing import Literal

from pydantic import BaseModel, Field


class DestinationHighlight(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    category: str = Field(min_length=2, max_length=80)
    reason_to_visit: str = Field(min_length=10, max_length=600)
    suggested_duration_hours: float = Field(ge=0.5, le=24)


class DestinationResearch(BaseModel):
    destination: str
    overview: str = Field(min_length=30, max_length=2500)
    recommended_areas: list[str] = Field(min_length=1, max_length=12)
    highlights: list[DestinationHighlight] = Field(min_length=1, max_length=15)
    best_for: list[str] = Field(default_factory=list, max_length=10)
    planning_notes: list[str] = Field(default_factory=list, max_length=15)
    limitations: list[str] = Field(default_factory=list, max_length=10)
    confidence: Literal["low", "medium", "high"] = "medium"


class BudgetLineItem(BaseModel):
    category: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=5, max_length=300)
    estimated_cost_usd: float = Field(ge=0, le=100000)
    cost_basis: str = Field(
        min_length=3,
        max_length=200,
        description="Explain whether this estimate is per group, per person, per day, or one-off.",
    )


class BudgetEstimateDraft(BaseModel):
    items: list[BudgetLineItem] = Field(min_length=1, max_length=20)
    assumptions: list[str] = Field(default_factory=list, max_length=15)
    savings_tips: list[str] = Field(default_factory=list, max_length=12)


class BudgetAnalysis(BaseModel):
    currency: Literal["USD"] = "USD"
    items: list[BudgetLineItem]
    estimated_total_usd: float = Field(ge=0)
    budget_usd: float | None
    remaining_budget_usd: float | None
    within_budget: bool | None
    estimated_cost_per_traveller_usd: float = Field(ge=0)
    assumptions: list[str] = Field(default_factory=list)
    savings_tips: list[str] = Field(default_factory=list)


class ItineraryActivity(BaseModel):
    time_of_day: str = Field(min_length=2, max_length=40)
    title: str = Field(min_length=2, max_length=160)
    location: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=10, max_length=700)
    estimated_cost_usd: float = Field(default=0, ge=0, le=100000)
    duration_hours: float = Field(default=1, ge=0.25, le=24)
    travel_note: str | None = Field(default=None, max_length=300)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class ItineraryDay(BaseModel):
    day_number: int = Field(ge=1, le=31)
    title: str = Field(min_length=2, max_length=160)
    theme: str = Field(min_length=2, max_length=160)
    activities: list[ItineraryActivity] = Field(min_length=1, max_length=12)
    daily_estimated_cost_usd: float = Field(ge=0)
    notes: list[str] = Field(default_factory=list, max_length=10)


class ItineraryDraft(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    summary: str = Field(min_length=20, max_length=2000)
    days: list[ItineraryDay] = Field(min_length=1, max_length=31)
    practical_tips: list[str] = Field(default_factory=list, max_length=15)
    assumptions: list[str] = Field(default_factory=list, max_length=15)


class PlanReview(BaseModel):
    is_valid: bool
    needs_refinement: bool
    issues: list[str] = Field(default_factory=list, max_length=20)
    recommendations: list[str] = Field(default_factory=list, max_length=15)
    review_summary: str = Field(min_length=10, max_length=1200)
