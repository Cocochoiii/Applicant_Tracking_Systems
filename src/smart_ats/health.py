"""Runtime health checks."""

from __future__ import annotations

from smart_ats.config import Settings


def run_health_checks(settings: Settings) -> dict[str, object]:
    checks = {
        "api_key_present": bool(settings.google_api_key),
        "model_configured": bool(settings.gemini_model.strip()),
        "temperature_in_range": 0.0 <= settings.gemini_temperature <= 1.0,
        "prompt_token_budget_valid": 1200 <= settings.max_prompt_tokens <= 12000,
        "app_env_valid": settings.app_env in {"development", "staging", "production"},
    }
    healthy = all(checks.values())
    return {
        "healthy": healthy,
        "checks": checks,
        "environment": settings.app_env,
    }

