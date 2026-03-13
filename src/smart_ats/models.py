"""Data models for ATS analysis results."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ATSAnalysisResult:
    match_percentage: int
    matched_keywords: list[str] = field(default_factory=list)
    missing_keywords: list[str] = field(default_factory=list)
    strengths: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)
    summary_feedback: str = ""
    improved_profile_summary: str = ""
    next_actions: list[str] = field(default_factory=list)

