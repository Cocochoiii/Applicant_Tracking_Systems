from __future__ import annotations

import json

import pytest

from smart_ats.processing_module import (
    _build_prompt,
    _compress_text_for_prompt,
    _coerce_schema,
    _extract_json_object,
    _normalize_result,
)


def test_extract_json_object_handles_fenced_json() -> None:
    payload = {"match_percentage": 80}
    raw = f"```json\n{json.dumps(payload)}\n```"
    parsed = _extract_json_object(raw)
    assert parsed["match_percentage"] == 80


def test_extract_json_object_handles_noisy_wrapped_response() -> None:
    raw = 'noise text {"match_percentage": 65, "matched_keywords": []} trailing text'
    parsed = _extract_json_object(raw)
    assert parsed["match_percentage"] == 65


def test_coerce_schema_fills_missing_and_types() -> None:
    coerced = _coerce_schema({"match_percentage": "91", "summary_feedback": 11})
    assert coerced["match_percentage"] == 91
    assert coerced["matched_keywords"] == []
    assert coerced["summary_feedback"] == "11"


def test_coerce_schema_rejects_non_object_payload() -> None:
    with pytest.raises(ValueError):
        _coerce_schema(["not", "a", "dict"])  # type: ignore[arg-type]


def test_normalize_result_deduplicates_and_removes_overlap() -> None:
    payload = {
        "match_percentage": 70,
        "matched_keywords": ["Python", "SQL"],
        "missing_keywords": ["python", "Kubernetes", "AWS"],
        "strengths": ["s1"],
        "risks": ["r1"],
        "summary_feedback": "feedback",
        "improved_profile_summary": "summary",
        "next_actions": ["a1"],
    }
    jd = "Python SQL Kubernetes AWS Docker API microservices"
    resume = "Experienced in Python SQL and Docker API development"
    result = _normalize_result(payload, jd, resume)

    matched_lower = [item.lower() for item in result.matched_keywords]
    missing_lower = [item.lower() for item in result.missing_keywords]
    assert "python" in matched_lower
    assert "python" not in missing_lower
    assert 0 <= result.match_percentage <= 100


def test_compress_text_for_prompt_reduces_large_text() -> None:
    long_text = "\n".join([f"Line {idx} required skills python sql docker aws kubernetes" for idx in range(600)])
    compressed, was_compressed = _compress_text_for_prompt(long_text, max_tokens=200)
    assert was_compressed is True
    assert len(compressed) < len(long_text)


def test_build_prompt_includes_language_and_role_instructions() -> None:
    prompt = _build_prompt(
        job_description="Need Python and SQL",
        resume_text="Resume has Python projects",
        analysis_language="Spanish",
        role_template="data_scientist",
    )
    assert "LANGUAGE INSTRUCTIONS" in prompt
    assert "Spanish" in prompt
    assert "ROLE TEMPLATE INSTRUCTIONS" in prompt
    assert "data science requirements" in prompt.lower()

