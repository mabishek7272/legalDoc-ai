import os
from app.config import Settings


def test_settings_loads_from_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg2://user:pass@db:5432/legal")
    monkeypatch.setenv("SERVICE_TOKEN", "test-service-token")
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("REDIS_URL", "redis://redis:6379/0")

    settings = Settings()

    assert settings.database_url == "postgresql+psycopg2://user:pass@db:5432/legal"
    assert settings.service_token == "test-service-token"
    assert settings.openrouter_api_key == "sk-or-test"
    assert settings.redis_url == "redis://redis:6379/0"
    assert settings.openrouter_base_url == "https://openrouter.ai/api/v1"


def test_settings_missing_required_env_raises(monkeypatch):
    for key in ("DATABASE_URL", "SERVICE_TOKEN", "OPENROUTER_API_KEY", "REDIS_URL"):
        monkeypatch.delenv(key, raising=False)

    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Settings()
