# backend/app/main.py
from fastapi import FastAPI

from app.api import auth, health, planning, trips, users
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    description="AI-powered multi-agent travel planning platform for Sri Lanka.",
    version="0.3.0",
)

app.include_router(health.router, prefix=settings.api_v1_prefix)
app.include_router(auth.router, prefix=settings.api_v1_prefix)
app.include_router(users.router, prefix=settings.api_v1_prefix)
app.include_router(trips.router, prefix=settings.api_v1_prefix)
app.include_router(planning.router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["Root"])
def root() -> dict[str, str]:
    return {
        "message": "Welcome to Sri Lanka Travel AI",
        "status": "running",
        "version": "0.3.0",
    }
