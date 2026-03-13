"""Streamlit entrypoint for Smart ATS."""

from __future__ import annotations

import os
import sys

import streamlit as st

# Ensure local package imports work when running from repo root.
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_PATH = os.path.join(PROJECT_ROOT, "src")
if SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

from smart_ats.config import Settings, load_settings
from smart_ats.health import run_health_checks
from smart_ats.input_module import validate_inputs
from smart_ats.observability import emit_event, get_logger, setup_logging
from smart_ats.output_module import render_analysis_result
from smart_ats.processing_module import (
    ATSAnalysisError,
    analyze_resume_with_meta,
    cache_stats,
)
from smart_ats.utility_module import extract_text_from_pdf


def main() -> None:
    st.set_page_config(page_title="Smart ATS", page_icon="ATS", layout="wide")
    st.title("Smart ATS - AI Resume Match Assistant")
    st.caption(
        "Analyze one or more resumes against a target role and get ATS score, "
        "keyword gaps, rewritten summary suggestions, and an action plan."
    )
    with st.expander("How to use this tool", expanded=False):
        st.write(
            "1) Paste the full job description. "
            "2) Upload a resume PDF with selectable text. "
            "3) Click Analyze My Resume to get score, keyword gaps, and improvement suggestions."
        )
    with st.expander("New user quick start", expanded=False):
        st.write(
            "- Use a complete job description with responsibilities and requirements.\n"
            "- Upload resume PDFs that contain selectable text.\n"
            "- For comparison, upload multiple resume versions in one run.\n"
            "- Start with `general` template, then switch to role-specific template for refinement."
        )

    settings = load_settings()
    setup_logging(settings)
    logger = get_logger("smart_ats.app")
    health = run_health_checks(settings)
    emit_event(logger, "app_start", app_env=settings.app_env, healthy=health["healthy"])

    with st.expander("System Health", expanded=False):
        st.write(f"Environment: `{settings.app_env}`")
        if health["healthy"]:
            st.success("All runtime checks passed.")
        else:
            st.error("One or more runtime checks failed.")
        checks = health["checks"]
        for name, passed in checks.items():
            st.write(f"- {name}: {'OK' if passed else 'FAIL'}")

    if not settings.google_api_key:
        st.error("Missing GOOGLE_API_KEY. Add it to your .env file before running analysis.")
        st.stop()

    left_col, right_col = st.columns([1, 1])

    with left_col:
        st.subheader("Input")
        sample_jd = (
            "Software Engineer (Backend)\n\n"
            "Responsibilities:\n"
            "- Build and maintain Python backend services and REST APIs.\n"
            "- Design scalable data models and optimize SQL queries.\n"
            "- Collaborate with product and frontend teams.\n"
            "- Write tests and participate in CI/CD and code reviews.\n\n"
            "Requirements:\n"
            "- 2+ years experience with Python and API development.\n"
            "- Strong SQL and relational database skills.\n"
            "- Experience with Docker and cloud platforms (AWS/GCP).\n"
            "- Understanding of distributed systems and observability.\n"
        )
        if "job_description_input" not in st.session_state:
            st.session_state["job_description_input"] = ""
        load_sample = st.button("Load sample job description")
        if load_sample:
            st.session_state["job_description_input"] = sample_jd
        job_description = st.text_area(
            "Paste the job description",
            height=260,
            placeholder="Paste the full job description here...",
            help="Include responsibilities, required skills, qualifications, and tools for better analysis.",
            key="job_description_input",
        )
        uploaded_files = st.file_uploader(
            "Upload resume file(s) (PDF)",
            type=["pdf"],
            accept_multiple_files=True,
        )
        st.caption("Supported file type: PDF with selectable text (not image-only scans).")
        analysis_language = st.selectbox(
            "Analysis language",
            options=["English", "Spanish", "French", "German", "Vietnamese"],
            index=0,
            help="Feedback and rewritten summary are generated in this language.",
        )
        role_template = st.selectbox(
            "Role template",
            options=["general", "software_engineer", "data_scientist", "product_manager"],
            index=0,
            help="Choose a role-specific analysis profile for better relevance.",
        )
        with st.expander("Advanced Model & Performance Controls", expanded=False):
            selected_model = st.text_input(
                "Gemini model",
                value=settings.gemini_model,
                help="Use a faster model for lower latency/cost or a stronger model for quality.",
            )
            selected_temperature = st.slider(
                "Temperature",
                min_value=0.0,
                max_value=1.0,
                value=float(settings.gemini_temperature),
                step=0.05,
                help="Lower values improve consistency and reduce random output variation.",
            )
            selected_max_tokens = st.slider(
                "Max prompt tokens (estimated)",
                min_value=1200,
                max_value=12000,
                value=int(settings.max_prompt_tokens),
                step=100,
                help="Controls compression threshold for long job descriptions and resumes.",
            )
        analyze_clicked = st.button("Analyze My Resume", type="primary")

    with right_col:
        st.subheader("Analysis Report")
        if analyze_clicked:
            if not uploaded_files:
                st.warning("Please upload at least one resume PDF first.")
                st.stop()

            resume_payloads: list[tuple[str, str]] = []
            for file in uploaded_files:
                resume_text, pdf_error = extract_text_from_pdf(file.read())
                if pdf_error:
                    st.warning(f"{file.name}: {pdf_error}")
                    st.stop()
                is_valid, message = validate_inputs(job_description, resume_text)
                if not is_valid:
                    st.warning(f"{file.name}: {message}")
                    st.stop()
                resume_payloads.append((file.name, resume_text))

            primary_name = st.selectbox(
                "Primary resume for detailed view",
                options=[name for name, _ in resume_payloads],
                index=0,
            )

            with st.spinner("Analyzing your resume against the job description..."):
                try:
                    runtime_settings = Settings(
                        app_env=settings.app_env,
                        google_api_key=settings.google_api_key,
                        gemini_model=selected_model.strip() or settings.gemini_model,
                        gemini_temperature=float(selected_temperature),
                        max_prompt_tokens=int(selected_max_tokens),
                        log_level=settings.log_level,
                        log_json=settings.log_json,
                    )
                    analyses: list[tuple[str, object, object]] = []
                    for resume_name, resume_text in resume_payloads:
                        result, meta = analyze_resume_with_meta(
                            job_description,
                            resume_text,
                            runtime_settings,
                            analysis_language=analysis_language,
                            role_template=role_template,
                        )
                        analyses.append((resume_name, result, meta))
                    emit_event(
                        logger,
                        "analysis_completed",
                        resumes=len(resume_payloads),
                        analysis_language=analysis_language,
                        role_template=role_template,
                    )
                except ATSAnalysisError as exc:
                    emit_event(logger, "analysis_failed", error=str(exc))
                    st.error(str(exc))
                    st.stop()
                except Exception as exc:  # noqa: BLE001
                    emit_event(logger, "analysis_failed_unhandled", error=str(exc))
                    st.error(f"Analysis failed: {exc}")
                    st.stop()

            selected = next(item for item in analyses if item[0] == primary_name)
            selected_result = selected[1]
            selected_meta = selected[2]

            render_analysis_result(selected_result)
            st.subheader("Performance Benchmark")
            perf_col1, perf_col2, perf_col3 = st.columns(3)
            with perf_col1:
                st.metric("Latency (ms)", f"{selected_meta.latency_ms:.1f}")
            with perf_col2:
                st.metric("Estimated Prompt Tokens", str(selected_meta.estimated_prompt_tokens))
            with perf_col3:
                st.metric("Cache Hit", "Yes" if selected_meta.cache_hit else "No")

            compression_notes: list[str] = []
            if selected_meta.job_description_compressed:
                compression_notes.append(
                    f"Job description compressed ({selected_meta.original_job_tokens} estimated tokens before compression)."
                )
            if selected_meta.resume_compressed:
                compression_notes.append(
                    f"Resume compressed ({selected_meta.original_resume_tokens} estimated tokens before compression)."
                )
            if compression_notes:
                st.info(" ".join(compression_notes))
            else:
                st.success("No prompt compression was needed for this run.")

            stats = cache_stats()
            st.caption(
                f"Cache stats - hits: {stats['hits']}, misses: {stats['misses']}, "
                f"size: {stats['currsize']}/{stats['maxsize']}"
            )

            if len(analyses) > 1:
                st.subheader("Comparative Resume Analysis")
                rows: list[dict[str, object]] = []
                for resume_name, result, meta in analyses:
                    rows.append(
                        {
                            "resume": resume_name,
                            "match_percentage": result.match_percentage,
                            "missing_keywords": len(result.missing_keywords),
                            "latency_ms": round(meta.latency_ms, 1),
                            "cache_hit": meta.cache_hit,
                        }
                    )
                rows = sorted(rows, key=lambda row: row["match_percentage"], reverse=True)
                st.dataframe(rows, use_container_width=True)
                best_resume = rows[0]["resume"]
                st.success(
                    f"Best performing resume for this job description: {best_resume}."
                )
        else:
            st.info("Your ATS report will appear here after analysis.")


if __name__ == "__main__":
    main()

