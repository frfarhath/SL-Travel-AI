# backend/app/core/config.py
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Sri Lanka Travel AI"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"

    database_url: str = (
        "postgresql+psycopg://travel_ai:travel_ai_dev_password@127.0.0.1:5440/travel_ai"
    )

    secret_key: str = "development-only-change-this-secret"
    access_token_expire_minutes: int = 60

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash"
    gemini_temperature: float = Field(default=0.2, ge=0.0, le=1.0)
    gemini_timeout_seconds: int = Field(default=60, ge=10, le=300)
    gemini_max_retries: int = Field(default=2, ge=0, le=5)

    intelligence_timeout_seconds: int = Field(default=15, ge=3, le=60)
    intelligence_user_agent: str = "SriLankaTravelAI/0.1 (travel planning application)"
    nominatim_url: str = "https://nominatim.openstreetmap.org/search"
    overpass_url: str = "https://overpass-api.de/api/interpreter"
    open_meteo_url: str = "https://api.open-meteo.com/v1/forecast"
    osrm_url: str = "https://router.project-osrm.org"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
