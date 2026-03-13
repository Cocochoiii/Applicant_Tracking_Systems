from __future__ import annotations

from pathlib import Path

from smart_ats.config import load_settings
from smart_ats.health import run_health_checks


def test_load_settings_reads_environment_specific_file(monkeypatch, tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(
        "GOOGLE_API_KEY=base-key\nGEMINI_MODEL=base-model\n",
        encoding="utf-8",
    )
    (tmp_path / ".env.production").write_text(
        "GOOGLE_API_KEY=prod-key\nLOG_LEVEL=WARNING\nLOG_JSON=true\n",
        encoding="utf-8",
    )

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("APP_ENV", "production")
    settings = load_settings()

    assert settings.app_env == "production"
    assert settings.google_api_key == "prod-key"
    assert settings.log_level == "WARNING"
    assert settings.log_json is True


def test_health_checks_fail_without_api_key(monkeypatch, tmp_path: Path) -> None:
    (tmp_path / ".env").write_text("GOOGLE_API_KEY=\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    settings = load_settings()
    status = run_health_checks(settings)
    assert status["healthy"] is False
    assert status["checks"]["api_key_present"] is False

