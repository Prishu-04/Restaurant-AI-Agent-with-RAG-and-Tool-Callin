"""Validated environment-backed application settings."""

from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    timezone: str = "Asia/Kolkata"
    database_url: str = "postgresql+asyncpg://app:app_password@localhost:5432/restaurant_ai"

    llm_provider: Literal["gemini", "ollama"] = "gemini"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.6-flash"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3"
    agent_max_tool_turns: int = Field(default=4, ge=1, le=8)
    agent_timeout_seconds: float = Field(default=20, gt=0, le=120)
    agent_max_context_chars: int = Field(default=16000, ge=1000, le=64000)
    max_request_bytes: int = Field(default=16384, ge=1024, le=1_048_576)

    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    embedding_dimensions: int = Field(default=384, gt=0)
    retrieval_top_k: int = Field(default=5, gt=0, le=50)
    retrieval_min_score: float = Field(default=0.35, ge=0, le=1)
    ingestion_chunk_size: int = Field(default=900, gt=0, le=10000)
    ingestion_chunk_overlap: int = Field(default=120, ge=0, le=9999)

    action_ttl_minutes: int = Field(default=10, gt=0, le=1440)
    demo_api_token: SecretStr
    demo_session_id: UUID | None = UUID("50000000-0000-4000-8000-000000000001")
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:8501"])
    rate_limit_per_minute: int = Field(default=30, gt=0)
    otel_exporter_otlp_endpoint: str | None = None

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, value: str) -> str:
        normalized = value.upper()
        if normalized not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("LOG_LEVEL must be a supported Python logging level")
        return normalized

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as error:
            raise ValueError("TIMEZONE must be a valid IANA timezone") from error
        return value

    @field_validator("embedding_dimensions")
    @classmethod
    def validate_embedding_dimensions(cls, value: int) -> int:
        if value != 384:
            raise ValueError("EMBEDDING_DIMENSIONS must match the configured 384-dimension model")
        return value

    @field_validator("ingestion_chunk_overlap")
    @classmethod
    def validate_chunk_overlap(cls, value: int, info) -> int:
        chunk_size = info.data.get("ingestion_chunk_size", 900)
        if value >= chunk_size:
            raise ValueError("INGESTION_CHUNK_OVERLAP must be smaller than INGESTION_CHUNK_SIZE")
        return value

    @field_validator("demo_api_token")
    @classmethod
    def validate_demo_api_token(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 32:
            raise ValueError("DEMO_API_TOKEN must contain at least 32 characters")
        return value

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, value: list[str]) -> list[str]:
        if any(not origin.startswith(("http://", "https://")) for origin in value):
            raise ValueError("CORS origins must be absolute HTTP(S) origins")
        return value
