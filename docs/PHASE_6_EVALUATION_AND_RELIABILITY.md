<!-- docs/PHASE_6_EVALUATION_AND_RELIABILITY.md -->

# Phase 6 — Evaluation and Reliability

## Objective

Introduce deterministic evaluation and regression coverage for the existing
Sri Lanka Travel AI multi-agent workflow without requiring paid LLM calls
during ordinary tests.

## Evaluation architecture

`backend/evals/metrics.py` independently evaluates structured outputs from:

- Destination Research Agent
- Budget Agent
- Itinerary Agent
- Validation Agent

The evaluator checks Pydantic schema validity, requested duration, sequential
day numbering, budget arithmetic, per-traveller calculations, budget status,
daily activity cost consistency and whether known issues are acknowledged.

## Score weights

| Check | Weight |
|---|---:|
| Schema validity | 25 |
| Duration match | 15 |
| Sequential day numbering | 10 |
| Budget total arithmetic | 15 |
| Per-traveller arithmetic | 10 |
| Budget status consistency | 10 |
| Daily activity cost consistency | 10 |
| Validation coverage | 5 |
| Total | 100 |

A case passes when its score is at least 80, all agent outputs satisfy
their Pydantic schemas, and all critical consistency checks pass. Critical
checks include requested duration, sequential day numbering, budget arithmetic,
per-traveller calculations, budget status, and daily activity cost consistency.

## Running the evaluation

From the backend directory:

`uv run python -m evals.run`

The default smoke dataset is synthetic and checks the evaluator itself.
It must not be presented as a measurement of live Gemini quality.

To evaluate real outputs, provide a JSON array using the same record structure
as `evals/datasets/phase6_smoke.json`:

`uv run python -m evals.run --input path/to/real_plans.json`

Reports are written to `backend/evals/reports/phase6_report.json`.

## Reliability strategy

- Keep ordinary tests independent of Gemini API access.
- Test provider permission failures and persisted failed-plan status.
- Keep the existing LangGraph refinement limit.
- Preserve graceful handling of unavailable external intelligence.
- Do not convert unavailable external data into invented facts.

## Limitations

The deterministic evaluator cannot establish factual correctness of attraction
descriptions, real-world price accuracy, route feasibility, safety, or
preference relevance. Those require curated reference data, human review,
or separately designed model-assisted evaluations.

Live model evaluations are intentionally not run as part of the default
test suite.