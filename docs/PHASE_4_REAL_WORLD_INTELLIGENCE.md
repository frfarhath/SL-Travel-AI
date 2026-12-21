# Phase 4 — Real-World Travel Intelligence

## Overview

Connects the existing multi-agent travel planning workflow to external real-world data sources through the existing Destination Research Agent.

## Integrations

| Provider | Purpose |
|---|---|
| Nominatim | Destination geocoding |
| OpenStreetMap Overpass | Nearby attractions, accommodation, restaurants, cafes and places of worship |
| Open-Meteo | Weather forecasts |
| OSRM | Driving route distance and duration |

## Architecture

The existing LangGraph orchestration remains unchanged. The Destination Research Agent uses TravelIntelligenceService to collect destination coordinates, nearby places and weather data.

Unavailable external sources are represented explicitly. The agent must not invent live data.

## Configuration

See .env.example for the intelligence timeout, User-Agent and external provider endpoint settings.

## External Service Limitations

Public services are suitable for development and demonstration, not guaranteed production infrastructure.

- Nominatim requires an identifiable User-Agent, attribution, caching and compliance with its public usage policy, including its maximum request rate of one request per second.
- Public Overpass instances have capacity constraints.
- The public OSRM demonstration server is best-effort.
- External service failures must never be presented as verified results.

Before production deployment, implement caching, rate limiting, retry/backoff, monitoring and provider capacity planning.

## Testing

Tests in backend/tests/test_phase4_intelligence.py use mocked responses and do not depend on live API calls.

Run from backend:

`powershell
uv run pytest -q
uv run ruff check app migrations tests
uv run mypy app
`"
"


Phase 4 implements backend real-world intelligence. Interactive maps and frontend presentation belong to Phase 5. Evaluation belongs to Phase 6.
