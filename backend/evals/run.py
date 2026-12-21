# backend/evals/run.py
"""Run deterministic travel-plan evaluations and write a JSON report."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean

from evals.metrics import evaluate_record


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate Sri Lanka Travel AI plan outputs.")
    parser.add_argument(
        "--input",
        default="evals/datasets/phase6_smoke.json",
        help="JSON file containing evaluation records.",
    )
    parser.add_argument(
        "--output",
        default="evals/reports/phase6_report.json",
        help="Output report path.",
    )
    parser.add_argument(
        "--minimum-score",
        type=float,
        default=80.0,
        help="Minimum average score required for success.",
    )

    args = parser.parse_args()
    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.is_file():
        parser.error(f"Evaluation input not found: {input_path}")

    with input_path.open(encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list) or not records:
        parser.error("Evaluation input must contain a non-empty JSON array.")

    results = [evaluate_record(record) for record in records]
    scores = [result["score"] for result in results]
    average_score = round(mean(scores), 2)

    report = {
        "project": "Sri Lanka Travel AI",
        "evaluation_version": "phase-6",
        "generated_at": datetime.now(UTC).isoformat(),
        "dataset": str(input_path),
        "total_cases": len(results),
        "passed_cases": sum(result["passed"] for result in results),
        "failed_cases": sum(not result["passed"] for result in results),
        "average_score": average_score,
        "minimum_score": args.minimum_score,
        "overall_passed": (
            average_score >= args.minimum_score and all(result["passed"] for result in results)
        ),
        "results": results,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\n========== PHASE 6 EVALUATION ==========")
    print(f"Cases:          {report['total_cases']}")
    print(f"Passed:         {report['passed_cases']}")
    print(f"Failed:         {report['failed_cases']}")
    print(f"Average score:  {average_score}/100")
    print(f"Minimum score:  {args.minimum_score}/100")
    print(f"Overall:        {'PASSED' if report['overall_passed'] else 'FAILED'}")
    print(f"Report:         {output_path.resolve()}")

    for result in results:
        print(
            f"  {result['case_id']}: {result['score']}/100 "
            f"({'PASS' if result['passed'] else 'FAIL'})"
        )
        for issue in result["issues"]:
            print(f"    - {issue}")

    return 0 if report["overall_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
