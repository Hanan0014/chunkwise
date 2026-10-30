from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str | None = None
    database_url_unpooled: str | None = None
    frontend_origin: str = "http://127.0.0.1:5173"
    jwt_secret: str | None = None
    groq_api_key: str | None = None
    groq_model: str = "openai/gpt-oss-120b"
    groq_reasoning_effort: str | None = "low"  # for reasoning models; thinking costs tokens
    # Tests only: a Postgres for tests that need pgvector (Neon `test` branch, direct URL).
    test_database_url: str | None = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
