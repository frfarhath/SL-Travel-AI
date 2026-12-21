import pytest
from pydantic import ValidationError

from app.core.config import DEVELOPMENT_SECRET, Settings


def test_development_configuration_keeps_local_defaults():
    settings = Settings(_env_file=None)

    assert settings.environment == "development"
    assert settings.secret_key == DEVELOPMENT_SECRET
    assert "travel_ai_dev_password" in settings.database_url


def test_production_accepts_strong_secret_and_postgresql_url():
    settings = Settings(
        _env_file=None,
        environment="production",
        secret_key="a-strong-production-secret-key-with-more-than-32-characters",
        database_url="postgresql+psycopg://app:secure-password@db:5432/travel_ai",
    )

    assert settings.environment == "production"


def test_production_rejects_development_secret():
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(
            _env_file=None,
            environment="production",
            secret_key=DEVELOPMENT_SECRET,
            database_url="postgresql+psycopg://app:secure-password@db:5432/travel_ai",
        )


def test_production_rejects_short_secret():
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(
            _env_file=None,
            environment="production",
            secret_key="too-short",
            database_url="postgresql+psycopg://app:secure-password@db:5432/travel_ai",
        )


def test_production_rejects_development_database_password():
    with pytest.raises(ValidationError, match="DATABASE_URL"):
        Settings(
            _env_file=None,
            environment="production",
            secret_key="a-strong-production-secret-key-with-more-than-32-characters",
            database_url=(
                "postgresql+psycopg://travel_ai:travel_ai_dev_password@db:5432/travel_ai"
            ),
        )


def test_production_rejects_non_postgresql_database():
    with pytest.raises(ValidationError, match="PostgreSQL"):
        Settings(
            _env_file=None,
            environment="production",
            secret_key="a-strong-production-secret-key-with-more-than-32-characters",
            database_url="sqlite:///production.db",
        )


def test_production_name_is_case_insensitive():
    settings = Settings(
        _env_file=None,
        environment="PRODUCTION",
        secret_key="a-strong-production-secret-key-with-more-than-32-characters",
        database_url="postgresql+psycopg://app:secure-password@db:5432/travel_ai",
    )

    assert settings.environment == "PRODUCTION"


def test_production_rejects_whitespace_padded_development_secret():
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(
            _env_file=None,
            environment="production",
            secret_key=f" {DEVELOPMENT_SECRET} ",
            database_url="postgresql+psycopg://app:secure-password@db:5432/travel_ai",
        )
