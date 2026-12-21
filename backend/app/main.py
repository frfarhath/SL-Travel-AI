# backend/app/main.py
from fastapi import FastAPI

from app.api.health import router as health_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Multi-Agent Travel Planning System for Sri Lanka",
)

app.include_router(health_router, prefix=settings.api_prefix)


@app.get("/", tags=["Root"])
async def root() -> dict[str, str]:
    return {
        "message": "Welcome to Sri Lanka Travel AI",
        "docs": "/docs",
        "health": f"{settings.api_prefix}/health",
    }
