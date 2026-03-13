from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

import smart_ats.processing_module as processing_module
from smart_ats.config import Settings
from smart_ats.processing_module import ATSAnalysisError, analyze_resume, analyze_resume_with_meta


class _FakeResponse:
    def __init__(self, text: str) -> None:
        self.text = text


class _FakeModel:
    def __init__(self, output_text: str, raise_on_call: bool = False) -> None:
        self.output_text = output_text
        self.raise_on_call = raise_on_call

    def generate_content(self, prompt: str, generation_config: dict[str, Any]) -> _FakeResponse:
        assert "JOB DESCRIPTION" in prompt
        assert "RESUME" in prompt
        assert generation_config["response_mime_type"] == "application/json"
        if self.raise_on_call:
            raise RuntimeError("network failure")
        return _FakeResponse(self.output_text)


def _fixture_text(name: str) -> str:
    path = Path(__file__).resolve().parents[1] / "fixtures" / name
    return path.read_text(encoding="utf-8")


def test_analyze_resume_success_with_mocked_gemini(monkeypatch: Any) -> None:
    fixture_data = _fixture_text("gemini_success.json")

    monkeypatch.setattr("smart_ats.processing_module.genai.configure", lambda **_: None)
    monkeypatch.setattr(
        "smart_ats.processing_module.genai.GenerativeModel",
        lambda _: _FakeModel(fixture_data),
    )

    settings = Settings(app_env="development", google_api_key="fake-key", gemini_model="gemini-test")
    result = analyze_resume(
        job_description="Python SQL Docker AWS Kubernetes API backend engineer role.",
        resume_text="I built Python APIs with SQL and Docker in production.",
        settings=settings,
    )
    assert 0 <= result.match_percentage <= 100
    assert len(result.matched_keywords) > 0
    assert isinstance(result.improved_profile_summary, str)


def test_analyze_resume_invalid_json_raises_analysis_error(monkeypatch: Any) -> None:
    invalid_text = _fixture_text("gemini_invalid.txt")

    monkeypatch.setattr("smart_ats.processing_module.genai.configure", lambda **_: None)
    monkeypatch.setattr(
        "smart_ats.processing_module.genai.GenerativeModel",
        lambda _: _FakeModel(invalid_text),
    )

    settings = Settings(app_env="development", google_api_key="fake-key", gemini_model="gemini-test")
    with pytest.raises(ATSAnalysisError):
        analyze_resume(
            job_description="Python SQL Docker AWS backend role",
            resume_text="Python SQL resume content",
            settings=settings,
        )


def test_analyze_resume_api_failure_raises_analysis_error(monkeypatch: Any) -> None:
    monkeypatch.setattr("smart_ats.processing_module.genai.configure", lambda **_: None)
    monkeypatch.setattr(
        "smart_ats.processing_module.genai.GenerativeModel",
        lambda _: _FakeModel("{}", raise_on_call=True),
    )

    settings = Settings(app_env="development", google_api_key="fake-key", gemini_model="gemini-test")
    with pytest.raises(ATSAnalysisError):
        analyze_resume(
            job_description="Python SQL Docker AWS backend role",
            resume_text="Python SQL resume content",
            settings=settings,
        )


def test_analyze_resume_with_meta_uses_cache_for_repeated_inputs(monkeypatch: Any) -> None:
    fixture_data = _fixture_text("gemini_success.json")
    processing_module._cached_model_payload.cache_clear()

    monkeypatch.setattr("smart_ats.processing_module.genai.configure", lambda **_: None)
    monkeypatch.setattr(
        "smart_ats.processing_module.genai.GenerativeModel",
        lambda _: _FakeModel(fixture_data),
    )

    settings = Settings(
        app_env="development",
        google_api_key="fake-key",
        gemini_model="gemini-test",
        gemini_temperature=0.2,
        max_prompt_tokens=1800,
    )
    _, first_meta = analyze_resume_with_meta(
        job_description="Python SQL Docker AWS Kubernetes backend role with CI/CD and APIs.",
        resume_text="Python SQL Docker resume content with backend API delivery.",
        settings=settings,
        analysis_language="French",
        role_template="software_engineer",
    )
    _, second_meta = analyze_resume_with_meta(
        job_description="Python SQL Docker AWS Kubernetes backend role with CI/CD and APIs.",
        resume_text="Python SQL Docker resume content with backend API delivery.",
        settings=settings,
        analysis_language="French",
        role_template="software_engineer",
    )

    assert first_meta.cache_hit is False
    assert second_meta.cache_hit is True
    assert second_meta.estimated_prompt_tokens <= settings.max_prompt_tokens
    assert second_meta.analysis_language == "French"
    assert second_meta.role_template == "software_engineer"

