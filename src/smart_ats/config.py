"""Application configuration and environment loading."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    app_env: str
    google_api_key: str
    gemini_model: str = "gemini-1.5-pro"
    gemini_temperature: float = 0.1
    max_prompt_tokens: int = 4500
    log_level: str = "INFO"
    log_json: bool = False


def _normalized_env(value: str) -> str:
    env = (value or "").strip().lower()
    if env not in {"development", "staging", "production"}:
        return "development"
    return env


def _load_env_files() -> str:
    """Load env files in precedence order and return active environment."""
    app_env = _normalized_env(os.getenv("APP_ENV", "development"))
    root = Path.cwd()

    # Base .env first, then environment-specific override.
    load_dotenv(dotenv_path=root / ".env", override=False)
    load_dotenv(dotenv_path=root / f".env.{app_env}", override=True)
    return app_env


def load_settings() -> Settings:
    """Load environment variables and return typed settings."""
    app_env = _load_env_files()

    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "gemini-1.5-pro").strip()
    temperature_raw = os.getenv("GEMINI_TEMPERATURE", "0.1").strip()
    max_prompt_tokens_raw = os.getenv("MAX_PROMPT_TOKENS", "4500").strip()
    log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO"
    log_json = os.getenv("LOG_JSON", "false").strip().lower() in {"1", "true", "yes"}

    try:
        temperature = float(temperature_raw)
    except ValueError:
        temperature = 0.1
    temperature = max(0.0, min(1.0, temperature))

    try:
        max_prompt_tokens = int(max_prompt_tokens_raw)
    except ValueError:
        max_prompt_tokens = 4500
    max_prompt_tokens = max(1200, min(12000, max_prompt_tokens))

    return Settings(
        app_env=app_env,
        google_api_key=api_key,
        gemini_model=model or "gemini-1.5-pro",
        gemini_temperature=temperature,
        max_prompt_tokens=max_prompt_tokens,
        log_level=log_level,
        log_json=log_json,
    )

