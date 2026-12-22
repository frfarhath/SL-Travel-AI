# Sri Lanka Travel AI 🇱🇰
### Multi-Agent AI Travel Planning System

An intelligent, multi-agent travel planning application that helps users explore Sri Lanka and generate personalized travel itineraries using coordinated AI agents, geographical data, weather information, and budget analysis.

Built with **LangGraph, LangChain, Google Gemini, LangSmith, FastAPI, React, and PostgreSQL**, the system demonstrates multi-agent orchestration, parallel workflow execution, conditional routing, iterative refinement, workflow observability, and automated AI output evaluation.

---

## ✨ Key Features

- **Multi-Agent Architecture:** Specialized AI agents collaborate to research destinations, analyze budgets, generate itineraries, and validate travel plans.
- **Intelligent Workflow Orchestration:** LangGraph coordinates agent execution, parallel processing, conditional transitions, and itinerary refinement.
- **Destination Intelligence:** Retrieves geographical and destination information using OpenStreetMap integrations.
- **Weather Intelligence:** Incorporates weather information through Open-Meteo integrations.
- **Personalized Travel Planning:** Generates itineraries based on travel preferences, interests, duration, budget, and other requirements.
- **Budget Analysis:** Analyzes estimated travel expenses and provides structured budget information.
- **Itinerary Validation:** Reviews generated plans and supports iterative refinement when validation identifies issues.
- **Live Workflow Progress:** Displays backend-driven planning progress based on actual workflow execution events.
- **Travel Planning History:** Persists generated plans and associated information in PostgreSQL.
- **LangSmith Observability:** Provides optional metadata-only tracing of the travel-planning workflow.
- **AI Evaluation Framework:** Evaluates generated travel plans against structural, budget, duration, and geographical consistency checks.
- **Interactive Frontend:** Provides a React-based interface for managing trips and exploring generated travel plans.

---

## 🏗️ System Architecture

The application follows a coordinated multi-agent architecture.

```mermaid
flowchart TD
    A[User] --> B[React Frontend]
    B --> C[FastAPI Backend]
    C --> D[Travel Planning Workflow]

    D --> E[LangGraph Orchestrator]

    E --> F[Destination Research Agent]
    E --> G[Budget Analysis Agent]

    F --> H[Itinerary Generation Agent]
    G --> H

    H --> I[Validation Agent]
    I --> J{Validation Passed?}

    J -->|No - Refinement Required| H
    J -->|Yes| K[Final Travel Plan]

    F --> L[OpenStreetMap]
    F --> M[Open-Meteo]

    K --> N[PostgreSQL]
    N --> B

    D -.-> O[LangSmith]
    O -.-> P[Workflow Metadata and Observability]
```

### Agent Responsibilities

| Agent | Responsibility |
|---|---|
| Destination Research Agent | Researches destinations and gathers relevant travel information. |
| Budget Analysis Agent | Analyzes estimated travel expenses and budget requirements. |
| Itinerary Generation Agent | Creates a structured itinerary using research and budget results. |
| Validation Agent | Reviews itinerary quality and determines whether refinement is necessary. |

### Workflow Execution

1. The user submits travel requirements through the frontend.
2. The backend constructs the planning context.
3. The LangGraph orchestrator initiates destination research and budget analysis in parallel.
4. The itinerary agent generates a personalized travel plan.
5. The validation agent evaluates the generated itinerary.
6. If refinement is required, the workflow conditionally returns to itinerary generation.
7. The completed plan is persisted and returned to the frontend.
8. When enabled, metadata-only workflow information is sent to LangSmith for observability.

---

## 🛠️ Technology Stack

### Backend and AI
- Python 3.12
- FastAPI
- LangChain
- LangGraph
- Google Gemini
- LangSmith
- Pydantic
- SQLAlchemy

### Frontend
- React
- TypeScript
- Vite
- React Leaflet
- Leaflet

### Database and External Services
- PostgreSQL
- OpenStreetMap
- Open-Meteo

### Testing, Evaluation, and Observability
- Pytest
- Ruff
- Automated backend regression tests
- Custom AI evaluation framework
- Structured evaluation reports
- LangSmith metadata-only workflow tracing

---

## 📁 Project Structure

```text
SL-Travel_AI/
│
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── observability/
│   │   │   └── langsmith.py
│   │   ├── schemas/
│   │   └── services/
│   │
│   ├── evals/
│   │   ├── evaluator.py
│   │   ├── run_evaluation.py
│   │   └── scenarios.json
│   │
│   ├── tests/
│   │   └── test_langsmith_observability.py
│   │
│   ├── .env.example
│   └── pyproject.toml
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── types/
│   │   └── ...
│   └── package.json
│
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.12+
- uv
- Node.js and npm
- PostgreSQL 16+
- Google Gemini API key

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd SL-Travel_AI
```

### 2. Configure the backend

```bash
cd backend
```

Create your environment file using the provided example:

```bash
cp .env.example .env
```

Configure the required database connection, Google Gemini API credentials, and other environment variables according to `.env.example`.

Install backend dependencies:

```bash
uv sync --group dev
```

Ensure PostgreSQL is running and configure the database before starting the application.

### 3. Start the backend

From the `backend` directory:

```bash
uv run uvicorn app.main:app --host 127.0.0.1 --port 8002 --reload
```

Backend:

`http://127.0.0.1:8002`

API documentation:

`http://127.0.0.1:8002/docs`

### 4. Configure and start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL displayed by Vite.

Ensure the frontend API configuration points to the backend running on port 8002.

---

## 🧪 Testing

Run the backend test suite from the repository root:

```bash
uv run --project backend pytest backend/tests -q
```

Run Ruff:

```bash
uv run --project backend ruff check backend
```

Run a backend syntax check:

```bash
uv run --project backend python -m py_compile backend/app/api/planning.py
```

Build the frontend:

```bash
cd frontend
npm run build
```

### AI Evaluation

The project includes a custom evaluation framework for assessing generated travel plans.

It checks:

- Itinerary structure and completeness.
- Requested duration consistency.
- Activity availability within itinerary days.
- Budget information and calculation consistency.
- Budget-limit compliance when specified.
- Geographical coordinate validity.
- Validation result structure.

Example evaluation command:

```bash
uv run --project backend python -m evals.run_evaluation --input "<PATH_TO_PLAN_JSON>" --expected-days 3 --budget-limit 250
```

Replace the input placeholder with a real generated travel plan JSON file.

Evaluation reports are generated under:

`backend/evals/reports/`

---

## 🔄 Real-Time Planning Progress

Unlike a simulated progress indicator, the planning progress interface uses backend-persisted workflow updates.

The frontend periodically retrieves the latest planning state and displays completed workflow milestones.

This provides visibility into:

- Destination research.
- Budget analysis.
- Itinerary generation.
- Plan validation.
- Iterative refinement.

---

## 📊 LangSmith Observability

IslandPath supports optional LangSmith integration for observing the travel-planning workflow.

The implementation uses explicit workflow-level tracing rather than automatically capturing all LangChain inputs and outputs.

### What is traced?

The metadata-only trace records operational information such as:

- Workflow type.
- Whether a destination was provided (boolean only).
- Trip duration.
- Traveller count.
- Agent count.
- Workflow completion status.
- Completed-agent count.
- Refinement passes.
- Optional model name and error type.

### Privacy-conscious design

The tracing integration is designed to avoid sending sensitive travel-planning information to LangSmith.

It does not intentionally include:

- Destination names.
- User identity or account information.
- Trip or database identifiers.
- Travel notes and personal preferences.
- Generated itinerary content.
- Raw prompts or model responses.

Errors are represented by exception type names rather than raw exception messages.

Automatic LangChain tracing is disabled using:

`LANGSMITH_TRACING=false`

### Configuration

LangSmith tracing is optional and controlled through backend environment variables.

Add the following configuration to `backend/.env`:

```env
LANGSMITH_TRACING=false
LANGSMITH_API_KEY=your_langsmith_api_key
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
LANGSMITH_PROJECT=islandpath-travel-ai

ISLANDPATH_LANGSMITH_ENABLED=true
```

Replace the API key placeholder with your own LangSmith API key.

The integration is best-effort: tracing failures should not interrupt travel-plan generation.

Keep API keys and environment files private. Never commit `.env` or expose API credentials in source code.

---

## 🔐 Security Considerations

The application uses authenticated API access, request validation, and database-backed persistence.

Before production deployment, additional security verification should cover:

- Authentication and authorization.
- Resource ownership enforcement.
- API rate limiting.
- CORS configuration.
- Secret management.
- Prompt injection and tool-execution boundaries.
- HTTPS and deployment configuration.

---

## 🎯 Project Objectives

This project demonstrates practical implementation of:

- Multi-Agent AI Systems.
- Agent Orchestration and Workflow Engineering.
- Parallel Agent Execution.
- Conditional Workflow Routing.
- Tool-Augmented AI Systems.
- Workflow Observability and Tracing.
- AI Output Evaluation.
- Backend and Frontend Integration.
- Persistent Workflow State Management.

---

## 👨‍💻 Project Status

The application has passed backend automated regression tests, frontend production build validation, and an end-to-end itinerary generation test in the development environment.

The LangSmith integration includes automated tests for metadata privacy, configuration, and failure handling. Live trace ingestion should be independently verified in the configured LangSmith project.

Further production security hardening and broader real-world AI quality benchmarking remain areas for improvement.

---

**Sri Lanka Travel AI — Intelligent Travel Planning Through Multi-Agent AI.**
