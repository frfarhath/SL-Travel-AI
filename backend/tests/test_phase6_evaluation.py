# backend/tests/test_phase6_evaluation.py
"""Tests for deterministic Phase 6 evaluation metrics."""

import json
from pathlib import Path

from evals.metrics import evaluate_record

DATASET = Path(__file__).resolve().parents[1] / "evals" / "datasets" / "phase6_smoke.json"


def load_records():
    return json.loads(DATASET.read_text(encoding="utf-8"))


def test_phase6_smoke_dataset_passes_all_evaluations():
    results = [evaluate_record(record) for record in load_records()]

    assert len(results) == 2
    assert all(result["passed"] for result in results)
    assert all(result["score"] == 100 for result in results)


def test_evaluator_detects_incorrect_itinerary_duration():
    record = load_records()[0]
    record["plan"]["itinerary"]["days"].pop()

    result = evaluate_record(record)

    assert result["checks"]["duration_match"] is False
    assert result["passed"] is False
    assert "duration_match" in result["issues"]


def test_evaluator_detects_budget_arithmetic_errors():
    record = load_records()[0]
    record["plan"]["budget_analysis"]["estimated_total_usd"] = 999

    result = evaluate_record(record)

    assert result["checks"]["budget_total_consistent"] is False
    assert result["passed"] is False


def test_evaluator_detects_inconsistent_daily_activity_costs():
    record = load_records()[0]
    record["plan"]["itinerary"]["days"][0]["daily_estimated_cost_usd"] = 999

    result = evaluate_record(record)

    assert result["checks"]["daily_activity_costs_consistent"] is False
    assert result["passed"] is False


def test_evaluator_detects_invalid_agent_schema():
    record = load_records()[0]
    record["plan"]["destination_research"]["confidence"] = "unknown"

    result = evaluate_record(record)

    assert result["checks"]["schema_valid"] is False
    assert result["passed"] is False
    assert "destination_research" in result["schema_errors"]


def test_evaluator_accepts_missing_optional_budget_limit():
    record = load_records()[0]
    record["request"]["budget_usd"] = None
    record["plan"]["budget_analysis"]["budget_usd"] = None
    record["plan"]["budget_analysis"]["remaining_budget_usd"] = None
    record["plan"]["budget_analysis"]["within_budget"] = None

    result = evaluate_record(record)

    assert result["checks"]["budget_status_consistent"] is True
