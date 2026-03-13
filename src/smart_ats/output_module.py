"""Rendering helpers for Streamlit output."""

from __future__ import annotations

import json
from dataclasses import asdict

import streamlit as st

from smart_ats.models import ATSAnalysisResult


def _score_band(score: int) -> tuple[str, str]:
    if score >= 80:
        return "Strong Match", "success"
    if score >= 60:
        return "Moderate Match", "warning"
    return "Low Match", "error"


def _missing_priority(keyword: str) -> int:
    """Heuristic score for keyword prioritization in UI."""
    value = keyword.strip()
    lower = value.lower()
    score = 0

    if any(char.isdigit() for char in value):
        score += 2
    if any(char in value for char in ["+", "#", ".", "-", "/"]):
        score += 2
    if len(value) >= 8:
        score += 1
    if value.isupper():
        score += 2
    if lower in {"python", "sql", "aws", "gcp", "docker", "kubernetes", "java", "react"}:
        score += 3

    return score


def _priority_missing_keywords(missing_keywords: list[str], top_n: int = 8) -> list[str]:
    ranked = sorted(
        missing_keywords,
        key=lambda item: (_missing_priority(item), len(item), item.lower()),
        reverse=True,
    )
    return ranked[:top_n]


def _build_text_report(result: ATSAnalysisResult) -> str:
    lines: list[str] = [
        "SMART ATS REPORT",
        "",
        f"Match Percentage: {result.match_percentage}%",
        "",
        "Matched Keywords:",
    ]
    lines.extend([f"- {item}" for item in result.matched_keywords] or ["- None"])
    lines.extend(["", "Missing Keywords:"])
    lines.extend([f"- {item}" for item in result.missing_keywords] or ["- None"])
    lines.extend(["", "Strengths:"])
    lines.extend([f"- {item}" for item in result.strengths] or ["- None"])
    lines.extend(["", "Risks / Gaps:"])
    lines.extend([f"- {item}" for item in result.risks] or ["- None"])
    lines.extend(["", "Summary Feedback:", result.summary_feedback or "None"])
    lines.extend(
        [
            "",
            "Improved Profile Summary:",
            result.improved_profile_summary or "None",
            "",
            "Next Actions:",
        ]
    )
    lines.extend([f"- {item}" for item in result.next_actions] or ["- None"])
    return "\n".join(lines).strip()


def render_analysis_result(result: ATSAnalysisResult) -> None:
    """Render ATS analysis report with Week 3 UX enhancements."""
    st.subheader("ATS Match Score")
    st.progress(result.match_percentage / 100)

    score_col, band_col = st.columns([1, 2])
    with score_col:
        st.metric("Match Percentage", f"{result.match_percentage}%")
    with band_col:
        label, level = _score_band(result.match_percentage)
        if level == "success":
            st.success(f"{label}: Your resume is closely aligned with the target role.")
        elif level == "warning":
            st.warning(f"{label}: Your resume is partially aligned and needs targeted updates.")
        else:
            st.error(f"{label}: Add missing core requirements before applying.")

    st.subheader("Priority Keyword Gaps")
    priority_gaps = _priority_missing_keywords(result.missing_keywords)
    if priority_gaps:
        st.write("\n".join([f"- {item}" for item in priority_gaps]))
    else:
        st.success("No high-priority keyword gaps detected.")

    st.subheader("Copy-Friendly Outputs")
    summary_copy = result.improved_profile_summary or ""
    st.caption("Use the copy icon in each code block.")
    st.code(summary_copy, language="markdown")
    st.code(", ".join(result.missing_keywords), language="text")

    report_txt = _build_text_report(result)
    report_json = json.dumps(asdict(result), indent=2)
    dl_col1, dl_col2 = st.columns(2)
    with dl_col1:
        st.download_button(
            "Download Report (.txt)",
            data=report_txt,
            file_name="smart_ats_report.txt",
            mime="text/plain",
        )
    with dl_col2:
        st.download_button(
            "Download Report (.json)",
            data=report_json,
            file_name="smart_ats_report.json",
            mime="application/json",
        )

    with st.expander("Keyword Analysis Details", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Matched Keywords**")
            if result.matched_keywords:
                st.write("\n".join([f"- {item}" for item in result.matched_keywords]))
            else:
                st.info("No matched keywords detected.")
        with col2:
            st.markdown("**Missing Keywords**")
            if result.missing_keywords:
                st.write("\n".join([f"- {item}" for item in result.missing_keywords]))
            else:
                st.success("No critical keyword gaps detected.")

    with st.expander("Strengths and Risks", expanded=False):
        st.markdown("**Strengths**")
        if result.strengths:
            st.write("\n".join([f"- {item}" for item in result.strengths]))
        else:
            st.info("No strengths returned by the model.")

        st.markdown("**Risks / Gaps**")
        if result.risks:
            st.write("\n".join([f"- {item}" for item in result.risks]))
        else:
            st.info("No major risks flagged.")

    with st.expander("AI Feedback and Action Plan", expanded=True):
        st.markdown("**Summary Feedback**")
        st.write(result.summary_feedback or "No summary feedback returned.")

        st.markdown("**AI-Generated Improved Profile Summary**")
        st.text_area(
            "Copy and adapt this summary:",
            value=summary_copy,
            height=180,
            label_visibility="collapsed",
        )

        st.markdown("**Next Actions**")
        if result.next_actions:
            st.write("\n".join([f"- {item}" for item in result.next_actions]))
        else:
            st.info("No action plan returned.")

