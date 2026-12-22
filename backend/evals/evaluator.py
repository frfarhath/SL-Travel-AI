from __future__ import annotations

from typing import Any


def _number(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def evaluate_plan(
    plan: dict[str, Any],
    expected_days: int | None = None,
    budget_limit: float | None = None,
) -> dict[str, Any]:
    """Evaluate a generated travel plan using deterministic quality checks."""
    issues: list[str] = []
    checks: dict[str, bool] = {}

    itinerary = plan.get("itinerary") or (plan.get("final_plan") or {}).get("itinerary") or {}
    days = itinerary.get("days") if isinstance(itinerary, dict) else None
    days = days if isinstance(days, list) else []

    checks["itinerary_exists"] = bool(days)
    if not checks["itinerary_exists"]:
        issues.append("The plan does not contain itinerary days.")

    checks["day_structure_valid"] = bool(days) and all(
        isinstance(day, dict) and isinstance(day.get("activities", []), list)
        for day in days
    )
    if days and not checks["day_structure_valid"]:
        issues.append("One or more itinerary days have an invalid activity structure.")

    if expected_days is not None:
        checks["requested_duration_matches"] = len(days) == expected_days
        if not checks["requested_duration_matches"]:
            issues.append(
                f"Expected {expected_days} itinerary days but received {len(days)}."
            )

    activities = [
        activity
        for day in days if isinstance(day, dict)
        for activity in (day.get("activities") or [])
        if isinstance(activity, dict)
    ]
    checks["activities_present"] = bool(activities)
    if not activities:
        issues.append("The itinerary contains no activities.")

    budget = (
        plan.get("budget_analysis")
        or (plan.get("final_plan") or {}).get("budget_analysis")
        or {}
    )
    total = _number(budget.get("estimated_total_usd")) if isinstance(budget, dict) else None
    items = budget.get("items", []) if isinstance(budget, dict) else []
    item_total = sum(
        value for item in items if isinstance(item, dict)
        if (value := _number(item.get("estimated_cost_usd"))) is not None
    ) if isinstance(items, list) else 0.0

    checks["budget_total_present"] = total is not None
    if total is None:
        issues.append("The budget estimate is missing or not numeric.")
    else:
        checks["budget_items_reconcile"] = (
            not items or abs(total - item_total) <= max(1.0, abs(total) * 0.02)
        )
        if not checks["budget_items_reconcile"]:
            issues.append("Budget item costs do not reconcile with the estimated total.")

    if budget_limit is not None and total is not None:
        checks["within_requested_budget"] = total <= budget_limit
        if total > budget_limit:
            issues.append("The estimated total exceeds the supplied budget limit.")

    coordinate_count = 0
    invalid_coordinates = 0
    for activity in activities:
        lat = _number(activity.get("latitude", activity.get("lat")))
        lon = _number(
            activity.get("longitude", activity.get("lon", activity.get("lng")))
        )
        if lat is None and lon is None:
            continue
        coordinate_count += 1
        if lat is None or lon is None or not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
            invalid_coordinates += 1

    checks["coordinates_valid"] = invalid_coordinates == 0
    if invalid_coordinates:
        issues.append(f"{invalid_coordinates} activities contain invalid coordinates.")

    validation = plan.get("validation") or (plan.get("final_plan") or {}).get("validation") or {}
    if isinstance(validation, dict) and validation:
        checks["validation_section_present"] = True
        if validation.get("is_valid") is False:
            issues.append("The plan's own validation result reports an invalid plan.")
    else:
        checks["validation_section_present"] = False
        issues.append("The plan does not contain a validation result.")

    passed = sum(checks.values())
    total_checks = len(checks)
    score = round((passed / total_checks) * 100, 2) if total_checks else 0.0

    return {
        "score": score,
        "passed_checks": passed,
        "total_checks": total_checks,
        "checks": checks,
        "issues": issues,
        "metrics": {
            "day_count": len(days),
            "activity_count": len(activities),
            "coordinate_count": coordinate_count,
            "invalid_coordinate_count": invalid_coordinates,
            "estimated_total_usd": total,
        },
    }
