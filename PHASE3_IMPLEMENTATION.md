# Sri Lanka Travel AI — Phase 3 Implementation

This is an overlay for the existing `frfarhath/SL-Travel-AI` repository.
It adds a LangGraph multi-agent planning workflow to the current FastAPI,
SQLAlchemy, PostgreSQL and Pydantic application.

## Included

- Destination Research specialist
- Budget specialist with deterministic cost aggregation
- Itinerary specialist
- Validation specialist and one bounded refinement pass
- Parallel destination and budget branches in LangGraph
- Gemini structured-output provider
- Provider injection for deterministic tests
- `travel_plans` persistence table linked to existing trips
- Authenticated plan-generation, list and detail endpoints
- SQLite API and graph tests

The agents use general model knowledge in this phase. They do not claim to
query live maps, weather, prices, opening hours, transport schedules or
availability. Those integrations belong in Phase 4.

## 1. Apply the overlay

Extract the ZIP into the existing repository root. Allow the listed files to
replace their existing counterparts. Do not replace `.env`, `uv.lock`,
Docker files, Alembic configuration, or existing migration history.

The included `backend/pyproject.toml` preserves the dependencies and tool
configuration from the audited `main` branch and adds:

- `langgraph>=1.0,<2.0`
- `langchain-google-genai>=4.0,<5.0`

## 2. Install dependencies

Open PowerShell:

```powershell
$ErrorActionPreference = "Stop"
Set-Location "D:\11\SL-Travel_AI\backend"

uv sync --group dev
```

This updates `uv.lock`. Do not manually edit the lock file.

## 3. Configure Gemini

Keep the existing `backend/.env` file. Add or update these settings without
printing or sharing the API key:

```dotenv
GEMINI_API_KEY="your-real-key"
GEMINI_MODEL="gemini-3.5-flash"
GEMINI_TEMPERATURE="0.2"
GEMINI_TIMEOUT_SECONDS="60"
GEMINI_MAX_RETRIES="2"
```

Never commit `.env`. The provider raises a controlled configuration error if
the key is absent. No real model calls are made by the included tests.

## 4. Generate the database migration

The audited repository stores Alembic scripts in `backend/migrations/`.
From the backend directory:

```powershell
uv run alembic current
uv run alembic revision --autogenerate -m "add travel plans"
```

Inspect the newly generated file under `backend/migrations/versions/`.
It should create only the `travel_plans` table and its trip foreign key/index.
It should not recreate users, profiles, or trips.

Then apply it:

```powershell
uv run alembic upgrade head
uv run alembic current
```

Do not hand-edit the existing Phase 2 migration.

## 5. Run validation

From `backend/`:

```powershell
uv run ruff check app migrations tests
uv run ruff format --check app migrations tests
uv run mypy app
uv run pytest -q
uv run alembic check
```

The Phase 2 tests must continue to pass. The new Phase 3 tests exercise the
graph using fake agents and the API using SQLite; they do not spend Gemini
tokens.

## 6. Start the backend

```powershell
uv run uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## 7. API flow

1. Register and log in using the existing authentication endpoints.
2. Create a trip using `POST /api/v1/trips`.
3. Generate a plan using `POST /api/v1/trips/{trip_id}/plans`.
4. List plans using `GET /api/v1/trips/{trip_id}/plans`.
5. Retrieve one plan using `GET /api/v1/trips/{trip_id}/plans/{plan_id}`.

Example request body:

```json
{
  "interests": ["culture", "nature", "local food"],
  "travel_style": "mid-range",
  "pace": "moderate",
  "accommodation_preference": "small hotels",
  "transport_preference": "public transport where practical",
  "dietary_requirements": [],
  "accessibility_requirements": null,
  "special_requests": "Include time for photography."
}
```

If the trip has no dates, `duration_days` can be supplied in the request.
If neither dates nor duration are supplied, the workflow assumes three days
and records that assumption in the final plan.

## 8. Important operational note

The endpoint currently runs the graph synchronously in the FastAPI worker.
This is appropriate for the current milestone and keeps infrastructure simple.
For long-running production jobs, Phase 6/7 can introduce a job queue or
durable workflow execution after load, retry, cancellation and deployment
requirements are measured. No Redis or LangGraph checkpoint database is
introduced in this phase.

Do not commit or push until the owner reviews the implementation, runs the
commands above, and explicitly approves the milestone.
