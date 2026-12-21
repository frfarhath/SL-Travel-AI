# backend/evals/metrics.py
"""Deterministic quality checks for generated travel plans."""

from __future__ import annotations

import math
from typing import Any

from pydantic import ValidationError

from app.agents.schemas import (
    BudgetAnalysis,
    DestinationResearch,
    ItineraryDraft,
    PlanReview,
)

WEIGHTS = {
    "schema_valid": 25,
    "duration_match": 15,
    "day_sequence_valid": 10,
    "budget_total_consistent": 15,
    "per_traveller_consistent": 10,
    "budget_status_consistent": 10,
    "daily_activity_costs_consistent": 10,
    "validation_covers_known_issues": 5,
}


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None

    result = float(value)
    return result if math.isfinite(result) else None


def _close(left: Any, right: Any, tolerance: float = 0.02) -> bool:
    a = _number(left)
    b = _number(right)

    return a is not None and b is not None and math.isclose(a, b, rel_tol=0.0, abs_tol=tolerance)


def evaluate_record(record: dict[str, Any]) -> dict[str, Any]:
    """Evaluate one record containing request and four structured agent outputs."""

    request = record.get("request", {})
    plan = record.get("plan", {})

    if not isinstance(request, dict) or not isinstance(plan, dict):
        raise ValueError("Each evaluation record needs request and plan objects.")

    budget = plan.get("budget_analysis", {})
    itinerary = plan.get("itinerary", {})
    validation = plan.get("validation", {})

    models = {
        "destination_research": DestinationResearch,
        "budget_analysis": BudgetAnalysis,
        "itinerary": ItineraryDraft,
        "validation": PlanReview,
    }

    schema_errors: dict[str, str] = {}
    parsed: dict[str, Any] = {}

    for name, model in models.items():
        try:
            parsed[name] = model.model_validate(plan.get(name))
        except (ValidationError, TypeError, ValueError) as exc:
            schema_errors[name] = str(exc)

    schema_valid = not schema_errors

    days = itinerary.get("days", [])
    days = days if isinstance(days, list) else []

    expected_days = request.get("duration_days")
    duration_match = (
        isinstance(expected_days, int)
        and not isinstance(expected_days, bool)
        and len(days) == expected_days
    )

    day_numbers = [day.get("day_number") if isinstance(day, dict) else None for day in days]
    day_sequence_valid = day_numbers == list(range(1, len(days) + 1))

    budget_items = budget.get("items", [])
    budget_items = budget_items if isinstance(budget_items, list) else []

    item_costs = [
        _number(item.get("estimated_cost_usd")) for item in budget_items if isinstance(item, dict)
    ]

    estimated_total = _number(budget.get("estimated_total_usd"))

    budget_total_consistent = (
        len(item_costs) == len(budget_items)
        and estimated_total is not None
        and _close(estimated_total, sum(item_costs))
    )

    travellers = request.get("travelers", request.get("travellers", 1))
    travellers = (
        travellers
        if isinstance(travellers, int) and not isinstance(travellers, bool) and travellers > 0
        else 1
    )

    per_traveller_consistent = estimated_total is not None and _close(
        budget.get("estimated_cost_per_traveller_usd"),
        estimated_total / travellers,
    )

    stated_budget = _number(request.get("budget_usd"))
    if stated_budget is None:
        stated_budget = _number(budget.get("budget_usd"))

    if stated_budget is None:
        budget_status_consistent = True
        within_budget = None
    else:
        within_budget = estimated_total is not None and estimated_total <= stated_budget
        budget_status_consistent = (
            _number(budget.get("budget_usd")) is not None
            and _close(budget.get("budget_usd"), stated_budget)
            and budget.get("within_budget") is within_budget
            and _close(
                budget.get("remaining_budget_usd"),
                stated_budget - estimated_total,
            )
            if estimated_total is not None
            else False
        )

    daily_activity_checks: list[bool] = []

    for day in days:
        if not isinstance(day, dict):
            daily_activity_checks.append(False)
            continue

        activities = day.get("activities", [])
        if not isinstance(activities, list):
            daily_activity_checks.append(False)
            continue

        costs = [
            _number(activity.get("estimated_cost_usd", 0))
            for activity in activities
            if isinstance(activity, dict)
        ]

        daily_activity_checks.append(
            len(costs) == len(activities)
            and _close(
                day.get("daily_estimated_cost_usd"),
                sum(costs),
            )
        )

    daily_activity_costs_consistent = bool(daily_activity_checks) and all(daily_activity_checks)

    known_issues = not duration_match or (stated_budget is not None and within_budget is False)

    review = validation if isinstance(validation, dict) else {}
    validation_covers_known_issues = (
        not known_issues or bool(review.get("needs_refinement")) or bool(review.get("issues"))
    )

    checks = {
        "schema_valid": schema_valid,
        "duration_match": duration_match,
        "day_sequence_valid": day_sequence_valid,
        "budget_total_consistent": budget_total_consistent,
        "per_traveller_consistent": per_traveller_consistent,
        "budget_status_consistent": budget_status_consistent,
        "daily_activity_costs_consistent": daily_activity_costs_consistent,
        "validation_covers_known_issues": validation_covers_known_issues,
    }

    score = round(
        sum(WEIGHTS[name] for name, passed in checks.items() if passed),
        2,
    )

    issues = [name for name, passed in checks.items() if not passed]

    return {
        "case_id": record.get("case_id", "unnamed"),
        "score": score,
        "passed": (
            schema_valid
            and score >= 80
            and all(
                checks[name]
                for name in (
                    "duration_match",
                    "day_sequence_valid",
                    "budget_total_consistent",
                    "per_traveller_consistent",
                    "budget_status_consistent",
                    "daily_activity_costs_consistent",
                )
            )
        ),
        "checks": checks,
        "issues": issues,
        "schema_errors": schema_errors,
    }
