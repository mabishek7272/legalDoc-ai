from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    database_url: str
    service_token: str
    openrouter_api_key: str
    redis_url: str
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    ai_request_timeout_seconds: float = 30.0
    ai_max_retries: int = 2
