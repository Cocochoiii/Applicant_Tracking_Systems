"""Core processing logic for Gemini-based ATS analysis."""

from __future__ import annotations

import json
import re
import time
from dataclasses import asdict, dataclass
from functools import lru_cache

import google.generativeai as genai

from smart_ats.config import Settings
from smart_ats.models import ATSAnalysisResult


class ATSAnalysisError(Exception):
    """Raised when ATS analysis fails due to API or response issues."""


@dataclass
class AnalysisMeta:
    """Execution metadata for performance and reliability reporting."""

    cache_hit: bool
    latency_ms: float
    estimated_prompt_tokens: int
    job_description_compressed: bool
    resume_compressed: bool
    original_job_tokens: int
    original_resume_tokens: int
    analysis_language: str
    role_template: str


PROMPT_TEMPLATE = """
You are an expert ATS resume analyst and career coach.
You must compare the RESUME against the JOB DESCRIPTION and return ONLY valid JSON.

Tasks:
1) Extract required skills, tools, qualifications, and responsibilities from the job description.
2) Compare resume content against those requirements.
3) Compute a realistic match percentage from 0-100 using this weighted rubric:
   - Core skills & tools coverage: 45%
   - Relevant role experience alignment: 30%
   - Education/certification fit: 15%
   - Domain/context alignment: 10%
4) Identify matched keywords and missing keywords.
5) Give concise summary feedback and write an improved profile summary tailored to the job.
6) Suggest concrete next actions to improve ATS pass probability.

Output rules:
- Return only JSON, without markdown, comments, or extra text.
- Use this exact schema and key names:
{{
  "match_percentage": integer,
  "matched_keywords": ["string"],
  "missing_keywords": ["string"],
  "strengths": ["string"],
  "risks": ["string"],
  "summary_feedback": "string",
  "improved_profile_summary": "string",
  "next_actions": ["string"]
}}
- Keep lists concise and non-duplicative.
- "improved_profile_summary" should be 3-5 sentences.
- "matched_keywords" and "missing_keywords" should contain concrete, ATS-relevant terms.

JOB DESCRIPTION:
{job_description}

RESUME:
{resume_text}
"""


REQUIRED_SCHEMA: dict[str, type] = {
    "match_percentage": int,
    "matched_keywords": list,
    "missing_keywords": list,
    "strengths": list,
    "risks": list,
    "summary_feedback": str,
    "improved_profile_summary": str,
    "next_actions": list,
}


_STOPWORDS = {
    "and",
    "the",
    "with",
    "for",
    "you",
    "your",
    "are",
    "this",
    "that",
    "will",
    "from",
    "have",
    "has",
    "our",
    "their",
    "they",
    "about",
    "role",
    "team",
    "work",
    "years",
    "year",
    "plus",
    "preferred",
    "required",
    "experience",
    "knowledge",
    "ability",
    "skills",
}

SUPPORTED_ANALYSIS_LANGUAGES = {
    "English",
    "Spanish",
    "French",
    "German",
    "Vietnamese",
}

ROLE_PROMPT_TEMPLATES = {
    "general": (
        "Use a general ATS rubric and focus on transferable skills, core qualifications, and role fit."
    ),
    "software_engineer": (
        "Prioritize software engineering requirements such as programming languages, frameworks, "
        "system design, testing, cloud, and deployment evidence."
    ),
    "data_scientist": (
        "Prioritize data science requirements such as statistics, machine learning, experimentation, "
        "data tooling, model deployment, and business impact."
    ),
    "product_manager": (
        "Prioritize product management requirements such as product strategy, roadmap execution, "
        "stakeholder alignment, metrics ownership, and customer impact."
    ),
}


def _estimate_tokens(text: str) -> int:
    """Rough token estimate (chars/4 heuristic)."""
    return max(1, int(round(len(text) / 4)))


def _compress_text_for_prompt(text: str, max_tokens: int) -> tuple[str, bool]:
    """Compress long text while keeping high-signal lines for prompting."""
    if _estimate_tokens(text) <= max_tokens:
        return text, False

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return text[: max_tokens * 4], True

    signal_pattern = re.compile(
        r"(required|requirements|responsibilities|skills|qualifications|experience|tools|summary|projects|technologies|education)",
        re.IGNORECASE,
    )
    ranked_lines = sorted(
        lines,
        key=lambda line: (
            1 if signal_pattern.search(line) else 0,
            len(re.findall(r"[A-Za-z0-9+#./-]+", line)),
            len(line),
        ),
        reverse=True,
    )

    target_chars = max_tokens * 4
    kept: list[str] = []
    used = 0
    for line in ranked_lines:
        if used + len(line) + 1 > target_chars:
            continue
        kept.append(line)
        used += len(line) + 1
        if used >= target_chars:
            break

    compressed = "\n".join(kept).strip()
    if not compressed:
        compressed = text[:target_chars]
    return compressed, True


def _normalize_language(language: str) -> str:
    normalized = (language or "").strip().title()
    if normalized not in SUPPORTED_ANALYSIS_LANGUAGES:
        return "English"
    return normalized


def _normalize_role_template(role_template: str) -> str:
    normalized = (role_template or "").strip().lower()
    if normalized not in ROLE_PROMPT_TEMPLATES:
        return "general"
    return normalized


def _build_prompt(
    job_description: str,
    resume_text: str,
    analysis_language: str,
    role_template: str,
) -> str:
    language = _normalize_language(analysis_language)
    role = _normalize_role_template(role_template)
    role_instruction = ROLE_PROMPT_TEMPLATES[role]
    language_instruction = (
        f"Write all generated feedback fields (summary_feedback, improved_profile_summary, next_actions) "
        f"in {language}. Keep JSON keys in English."
    )
    base_prompt = PROMPT_TEMPLATE.format(
        job_description=job_description,
        resume_text=resume_text,
    )
    return (
        f"{base_prompt}\n\n"
        f"ROLE TEMPLATE INSTRUCTIONS:\n{role_instruction}\n\n"
        f"LANGUAGE INSTRUCTIONS:\n{language_instruction}"
    )


def _extract_json_object(text: str) -> dict:
    """Extract a JSON object from model output safely."""
    cleaned = text.strip()

    fenced_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
    if fenced_match:
        cleaned = fenced_match.group(1)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        first = cleaned.find("{")
        last = cleaned.rfind("}")
        if first != -1 and last != -1 and last > first:
            return json.loads(cleaned[first : last + 1])
        raise


def _keyword_norm(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _tokenize_keywords(text: str) -> list[str]:
    tokens = re.split(r"[^A-Za-z0-9+#./-]+", text)
    normalized: list[str] = []
    for token in tokens:
        value = token.strip().lower()
        if len(value) < 2:
            continue
        if value in _STOPWORDS:
            continue
        normalized.append(value)
    return normalized


def _extract_required_keywords(job_description: str, limit: int = 40) -> list[str]:
    """Extract ATS-relevant keyword candidates from JD text."""
    counts: dict[str, int] = {}
    for token in _tokenize_keywords(job_description):
        counts[token] = counts.get(token, 0) + 1

    prioritized = sorted(counts.items(), key=lambda item: (-item[1], -len(item[0]), item[0]))
    return [token for token, _ in prioritized[:limit]]


def _infer_keyword_coverage(
    job_description: str, resume_text: str
) -> tuple[list[str], list[str], int]:
    """Infer deterministic keyword match/miss as quality fallback."""
    required = _extract_required_keywords(job_description)
    if not required:
        return [], [], 0

    resume_norm = _keyword_norm(resume_text)
    matched: list[str] = []
    missing: list[str] = []

    for keyword in required:
        pattern = re.escape(keyword)
        if re.search(rf"(^|\W){pattern}($|\W)", resume_norm):
            matched.append(keyword)
        else:
            missing.append(keyword)

    inferred_score = int(round((len(matched) / max(1, len(required))) * 100))
    return matched, missing, inferred_score


def _dedupe_preserve_order(values: list[str], limit: int = 25) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in values:
        cleaned = item.strip()
        key = _keyword_norm(cleaned)
        if not cleaned or key in seen:
            continue
        seen.add(key)
        ordered.append(cleaned)
        if len(ordered) >= limit:
            break
    return ordered


def _coerce_schema(payload: dict) -> dict:
    """Enforce required keys and basic expected value types."""
    if not isinstance(payload, dict):
        raise ValueError("Model output is not a JSON object.")

    coerced: dict[str, object] = {}
    for key, expected_type in REQUIRED_SCHEMA.items():
        value = payload.get(key)
        if value is None:
            value = [] if expected_type is list else (0 if expected_type is int else "")

        if expected_type is list:
            if not isinstance(value, list):
                value = [str(value)] if str(value).strip() else []
        elif expected_type is int:
            if not isinstance(value, int):
                try:
                    value = int(value)
                except (ValueError, TypeError):
                    value = 0
        else:  # str
            if not isinstance(value, str):
                value = str(value)
        coerced[key] = value

    return coerced


def _normalize_result(payload: dict, job_description: str, resume_text: str) -> ATSAnalysisResult:
    """Normalize schema and improve keyword-gap reliability."""
    payload = _coerce_schema(payload)

    match_percentage = payload["match_percentage"]
    if not isinstance(match_percentage, int):
        try:
            match_percentage = int(match_percentage)
        except (ValueError, TypeError):
            match_percentage = 0
    model_score = max(0, min(100, match_percentage))

    def ensure_list_strings(value: object) -> list[str]:
        if not isinstance(value, list):
            return []
        return [str(item).strip() for item in value if str(item).strip()]

    model_matched = ensure_list_strings(payload.get("matched_keywords"))
    model_missing = ensure_list_strings(payload.get("missing_keywords"))
    inferred_matched, inferred_missing, inferred_score = _infer_keyword_coverage(
        job_description, resume_text
    )

    # Blend model extraction with deterministic fallback for higher consistency.
    matched_keywords = _dedupe_preserve_order(model_matched + inferred_matched, limit=30)
    missing_keywords = _dedupe_preserve_order(model_missing + inferred_missing, limit=30)

    # Avoid overlap after blending.
    matched_norm = {_keyword_norm(item) for item in matched_keywords}
    missing_keywords = [item for item in missing_keywords if _keyword_norm(item) not in matched_norm]

    if matched_keywords or missing_keywords:
        coverage_score = int(
            round((len(matched_keywords) / max(1, len(matched_keywords) + len(missing_keywords))) * 100)
        )
    else:
        coverage_score = inferred_score

    # Favor model score while stabilizing with deterministic coverage.
    blended_score = int(round((0.7 * model_score) + (0.3 * coverage_score)))
    blended_score = max(0, min(100, blended_score))

    return ATSAnalysisResult(
        match_percentage=blended_score,
        matched_keywords=matched_keywords,
        missing_keywords=missing_keywords,
        strengths=ensure_list_strings(payload.get("strengths")),
        risks=ensure_list_strings(payload.get("risks")),
        summary_feedback=str(payload.get("summary_feedback", "")).strip(),
        improved_profile_summary=str(payload.get("improved_profile_summary", "")).strip(),
        next_actions=ensure_list_strings(payload.get("next_actions")),
    )


@lru_cache(maxsize=128)
def _cached_model_payload(
    job_description: str,
    resume_text: str,
    api_key: str,
    gemini_model: str,
    gemini_temperature: float,
    max_prompt_tokens: int,
    analysis_language: str,
    role_template: str,
) -> dict:
    """Call Gemini and cache raw payload for repeated identical inputs."""
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(gemini_model)

    jd_budget = max(500, int(max_prompt_tokens * 0.45))
    resume_budget = max(500, int(max_prompt_tokens * 0.55))
    compressed_jd, _ = _compress_text_for_prompt(job_description.strip(), jd_budget)
    compressed_resume, _ = _compress_text_for_prompt(resume_text.strip(), resume_budget)

    prompt = _build_prompt(
        job_description=compressed_jd,
        resume_text=compressed_resume,
        analysis_language=analysis_language,
        role_template=role_template,
    )
    try:
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": gemini_temperature,
                "response_mime_type": "application/json",
            },
        )
    except Exception as exc:  # noqa: BLE001
        raise ATSAnalysisError(
            "Failed to contact Gemini service. Please retry in a moment."
        ) from exc

    raw = response.text or "{}"
    try:
        return _extract_json_object(raw)
    except Exception as exc:  # noqa: BLE001
        raise ATSAnalysisError(
            "Gemini returned an invalid analysis format. Please retry with the same inputs."
        ) from exc


def analyze_resume_with_meta(
    job_description: str,
    resume_text: str,
    settings: Settings,
    analysis_language: str = "English",
    role_template: str = "general",
) -> tuple[ATSAnalysisResult, AnalysisMeta]:
    normalized_language = _normalize_language(analysis_language)
    normalized_role = _normalize_role_template(role_template)

    """Analyze resume and return result with performance metadata."""
    normalized_jd = job_description.strip()
    normalized_resume = resume_text.strip()
    original_job_tokens = _estimate_tokens(normalized_jd)
    original_resume_tokens = _estimate_tokens(normalized_resume)

    jd_budget = max(500, int(settings.max_prompt_tokens * 0.45))
    resume_budget = max(500, int(settings.max_prompt_tokens * 0.55))
    _, jd_compressed = _compress_text_for_prompt(normalized_jd, jd_budget)
    _, resume_compressed = _compress_text_for_prompt(normalized_resume, resume_budget)

    cache_before = _cached_model_payload.cache_info()
    started = time.perf_counter()
    payload = _cached_model_payload(
        normalized_jd,
        normalized_resume,
        settings.google_api_key,
        settings.gemini_model,
        settings.gemini_temperature,
        settings.max_prompt_tokens,
        normalized_language,
        normalized_role,
    )
    latency_ms = (time.perf_counter() - started) * 1000
    cache_after = _cached_model_payload.cache_info()
    cache_hit = cache_after.hits > cache_before.hits

    result = _normalize_result(payload, normalized_jd, normalized_resume)
    estimated_prompt_tokens = min(
        settings.max_prompt_tokens,
        int(round((original_job_tokens if not jd_compressed else jd_budget) +
                  (original_resume_tokens if not resume_compressed else resume_budget))),
    )

    meta = AnalysisMeta(
        cache_hit=cache_hit,
        latency_ms=latency_ms,
        estimated_prompt_tokens=estimated_prompt_tokens,
        job_description_compressed=jd_compressed,
        resume_compressed=resume_compressed,
        original_job_tokens=original_job_tokens,
        original_resume_tokens=original_resume_tokens,
        analysis_language=normalized_language,
        role_template=normalized_role,
    )
    return result, meta


def analyze_resume(
    job_description: str,
    resume_text: str,
    settings: Settings,
    analysis_language: str = "English",
    role_template: str = "general",
) -> ATSAnalysisResult:
    """Backward-compatible wrapper for analysis result only."""
    result, _ = analyze_resume_with_meta(
        job_description,
        resume_text,
        settings,
        analysis_language=analysis_language,
        role_template=role_template,
    )
    return result


def cache_stats() -> dict[str, int]:
    """Expose cache metrics for diagnostics and benchmarks."""
    info = _cached_model_payload.cache_info()
    return {
        "hits": info.hits,
        "misses": info.misses,
        "currsize": info.currsize,
        "maxsize": info.maxsize,
    }


def result_to_json(result: ATSAnalysisResult) -> str:
    """Serialize result for debugging or optional export."""
    return json.dumps(asdict(result), indent=2)

