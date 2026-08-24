"""
Environment-based configuration for the AI Interview Copilot backend.

All secrets and environment-dependent values MUST come from the
environment (.env in local dev). Nothing here is hardcoded.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- LLM provider ---
    llm_provider: str = "anthropic"  # anthropic | openai | gemini
    llm_model: str = "claude-sonnet-4-6"
    llm_api_key: str = ""
    llm_temperature_classification: float = 0.0
    llm_temperature_generation: float = 0.3
    llm_temperature_evaluation: float = 0.0
    llm_max_tokens: int = 1500

    # --- Speech to text ---
    whisper_model: str = "base"
    whisper_device: str = "cpu"  # cpu | cuda
    whisper_compute_type: str = "int8"  # int8 is fast and accurate enough on CPU
    max_upload_bytes: int = 25 * 1024 * 1024  # 25MB — generous for a single spoken question

    # --- App ---
    app_env: str = "local"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance — read once, reused everywhere."""
    return Settings()
