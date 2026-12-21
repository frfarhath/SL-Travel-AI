# Sri Lanka Travel AI

**Multi-Agent Travel Planning System**

An AI-powered travel planning application for discovering Sri Lanka,
creating personalized itineraries, understanding budgets, and making
informed travel decisions.

## Technology

- Backend: Python 3.12, FastAPI
- Agent orchestration: LangGraph
- LLM: Google Gemini
- Frontend: React, TypeScript, Vite
- Database: PostgreSQL
- Maps: OpenStreetMap
- Weather: Open-Meteo

## Development

Backend:
- cd backend
- uv sync --group dev
- uv run uvicorn app.main:app --reload

Frontend:
- cd frontend
- npm install
- npm run dev

Database:
- docker compose up -d db

API documentation: http://127.0.0.1:8000/docs
Frontend: http://127.0.0.1:5173
