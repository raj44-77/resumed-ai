"""
Centralized, typed application configuration.

All environment variables are prefixed with RESUMED_AI_ (ADR-014).
Values are validated by Pydantic at import time — the app fails fast
if a required value is missing or malformed.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from RESUMED_AI_* environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="RESUMED_AI_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---- Groq LLM ----
    groq_api_key: str = Field(default="", description="Groq API key")
    groq_model: str = Field(
        default="llama-3.3-70b-versatile",
        description="Groq model ID",
    )

    # ---- File handling ----
    max_file_size_mb: int = Field(default=5, ge=1, le=50)
    allowed_extensions: str = Field(default="pdf,docx")
    temp_dir: Path = Field(default=Path("./temp"))

    # ---- Logging ----
    log_level: str = Field(default="INFO")

    # ---- LLM workflow ----
    max_retries: int = Field(default=2, ge=0, le=5)

    # ---- Scoring weights (must sum to 1.0) ----
    score_w_exact: float = Field(default=0.40, ge=0.0, le=1.0)
    score_w_semantic: float = Field(default=0.30, ge=0.0, le=1.0)
    score_w_experience: float = Field(default=0.20, ge=0.0, le=1.0)
    score_w_keywords: float = Field(default=0.10, ge=0.0, le=1.0)

    # ---- API / CORS ----
    cors_origins: str = Field(
        default="http://localhost:8000,http://localhost:5500"
    )
    rate_limit_per_minute: int = Field(default=10, ge=1)

    # ---- Derived helpers (not env vars) ----
    @property
    def allowed_extensions_set(self) -> set[str]:
        """Parsed set of lowercase extensions without leading dot."""
        return {
            ext.strip().lower().lstrip(".")
            for ext in self.allowed_extensions.split(",")
            if ext.strip()
        }

    @property
    def cors_origins_list(self) -> list[str]:
        """Parsed list of CORS origins."""
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def max_file_size_bytes(self) -> int:
        """Max upload size in bytes."""
        return self.max_file_size_mb * 1024 * 1024

    def validate_weights_sum(self) -> None:
        """Raise if scoring weights do not sum to 1.0 (within tolerance)."""
        total = (
            self.score_w_exact
            + self.score_w_semantic
            + self.score_w_experience
            + self.score_w_keywords
        )
        if abs(total - 1.0) > 0.001:
            raise ValueError(
                f"Scoring weights must sum to 1.0, got {total:.4f}"
            )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings singleton — instantiated once per process."""
    settings = Settings()
    settings.validate_weights_sum()
    return settings


# Convenience import: `from app.core.config import settings`
settings = get_settings()