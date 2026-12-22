from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from evals.evaluator import evaluate_plan


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate a saved Sri Lanka Travel AI plan JSON file."
    )
    parser.add_argument("--input", required=True, help="Path to a saved plan JSON file.")
    parser.add_argument("--expected-days", type=int)
    parser.add_argument("--budget-limit", type=float)
    parser.add_argument("--output-dir", default="evals/reports")
    args = parser.parse_args()

    source = Path(args.input)
    if not source.is_file():
        parser.error(f"Input file does not exist: {source}")

    plan = json.loads(source.read_text(encoding="utf-8-sig"))
    if not isinstance(plan, dict):
        parser.error("The input JSON must contain a plan object.")

    result = evaluate_plan(plan, args.expected_days, args.budget_limit)
    report = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "source": str(source),
        "result": result,
    }

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "latest_evaluation.json"
    md_path = output_dir / "latest_evaluation.md"

    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = [
        "# Sri Lanka Travel AI — Plan Evaluation",
        "",
        f"- Score: **{result['score']} / 100**",
        f"- Checks passed: **{result['passed_checks']} / {result['total_checks']}**",
        f"- Days: {result['metrics']['day_count']}",
        f"- Activities: {result['metrics']['activity_count']}",
        f"- Estimated total: {result['metrics']['estimated_total_usd']} USD",
        "",
        "## Checks",
    ]
    lines.extend(
        f"- {'PASS' if passed else 'FAIL'} — {name}"
        for name, passed in result["checks"].items()
    )
    lines.extend(["", "## Issues"])
    lines.extend(f"- {issue}" for issue in result["issues"] or ["No issues detected."])
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps(report, indent=2))
    print(f"\nJSON report: {json_path}")
    print(f"Markdown report: {md_path}")
    return 0 if not result["issues"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
