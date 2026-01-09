from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    environment: str = Field(default="dev")

    database_url: str = Field(default="postgresql+asyncpg://shopassist:shopassist@localhost:5432/shopassist")
    redis_url: str = Field(default="redis://localhost:6379/0")

    jwt_secret: str = Field(default="dev-insecure-jwt-secret")
    jwt_issuer: str = Field(default="shopassist")
    jwt_audience: str = Field(default="shopassist-admin")
    jwt_access_token_minutes: int = Field(default=60)

    encryption_key: str = Field(
        default="",
        description="Fernet key (base64) for encrypting secrets at rest.",
    )
    pii_hash_key: str = Field(
        default="dev-insecure-pii-hash-key",
        description="Server-side secret used to hash customer emails for caches.",
    )

    cors_allow_origins: str = Field(default="http://localhost:3000")

    # Agent defaults (MVP)
    llm_provider: str = Field(default="ollama")  # ollama | openai_compat
    ollama_base_url: str = Field(default="http://localhost:11434")
    openai_api_key: str | None = Field(default=None)
    openai_base_url: str = Field(default="https://api.openai.com/v1")
    openai_model: str = Field(default="gpt-4o-mini")

    # Retrieval defaults (can be overridden per-store later)
    default_min_confidence_autosend: float = Field(default=0.80)
    default_min_similarity_threshold: float = Field(default=0.25)


settings = Settings()

