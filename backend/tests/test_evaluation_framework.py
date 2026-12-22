from evals.evaluator import evaluate_plan


def valid_plan():
    return {
        "itinerary": {
            "days": [
                {
                    "day_number": 1,
                    "activities": [
                        {
                            "location": "Sigiriya",
                            "latitude": 7.957,
                            "longitude": 80.760,
                        }
                    ],
                },
                {"day_number": 2, "activities": [{"location": "Kandy"}]},
            ]
        },
        "budget_analysis": {
            "estimated_total_usd": 100,
            "items": [
                {"category": "Transport", "estimated_cost_usd": 60},
                {"category": "Food", "estimated_cost_usd": 40},
            ],
        },
        "validation": {"is_valid": True, "needs_refinement": False},
    }


def test_evaluator_accepts_valid_plan():
    result = evaluate_plan(valid_plan(), expected_days=2, budget_limit=150)
    assert result["score"] == 100
    assert result["issues"] == []


def test_evaluator_detects_wrong_duration():
    result = evaluate_plan(valid_plan(), expected_days=3)
    assert result["checks"]["requested_duration_matches"] is False
    assert any("Expected 3" in issue for issue in result["issues"])


def test_evaluator_detects_budget_mismatch():
    plan = valid_plan()
    plan["budget_analysis"]["estimated_total_usd"] = 200
    result = evaluate_plan(plan)
    assert result["checks"]["budget_items_reconcile"] is False


def test_evaluator_detects_invalid_coordinates():
    plan = valid_plan()
    plan["itinerary"]["days"][0]["activities"][0]["latitude"] = 120
    result = evaluate_plan(plan)
    assert result["checks"]["coordinates_valid"] is False


def test_evaluator_detects_budget_overrun():
    result = evaluate_plan(valid_plan(), budget_limit=80)
    assert result["checks"]["within_requested_budget"] is False
