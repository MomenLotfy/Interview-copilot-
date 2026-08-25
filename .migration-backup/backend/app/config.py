"""
Environment-based configuration for the AI Interview Copilot backend.

All secrets and environment-dependent values MUST come from the
environment (.env in local dev, Replit Secrets in production).
Nothing here is hardcoded.
"""

import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- LLM provider ---
    # One of: anthropic | openai | gemini | groq
    llm_provider: str = "groq"
    # Must be set in the environment. No hardcoded fallback model — the
    # previously used `llama-3.1-8b-instant` was retired by Groq and would
    # cause a 404 model_not_found. We fail loudly if this is missing instead
    # of silently picking a model that may also disappear.
    llm_model: str = ""
    llm_api_key: str = ""
    llm_temperature_classification: float = 0.0
    llm_temperature_generation: float = 0.3
    llm_temperature_evaluation: float = 0.0
    llm_max_tokens: int = 1500

    # --- Speech to text ---
    whisper_model: str = "base"
    whisper_device: str = "cpu"  # cpu | cuda
    whisper_compute_type: str = "int8"
    max_upload_bytes: int = 25 * 1024 * 1024  # 25MB

    # --- App ---
    app_env: str = "local"
    log_level: str = "INFO"
    # Comma-separated list of allowed frontend origins.
    # In production / Replit, set this to the deployed frontend URL
    # (e.g. https://<repl-name>.<user>.repl.co).
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def host(self) -> str:
        # Replit / containerized deployments must bind to 0.0.0.0, not 127.0.0.1.
        return os.getenv("HOST", "0.0.0.0")

    @property
    def port(self) -> int:
        # Replit sets PORT automatically. Local dev defaults to 8000.
        try:
            return int(os.getenv("PORT", "8000"))
        except (TypeError, ValueError):
            return 8000


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance — read once, reused everywhere."""
    return Settings()
