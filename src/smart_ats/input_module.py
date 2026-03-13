"""Input validation logic for user-provided resume and job description."""

from __future__ import annotations


def validate_inputs(job_description: str, resume_text: str) -> tuple[bool, str]:
    """Validate the minimum required input quality before analysis."""
    cleaned_jd = job_description.strip()
    cleaned_resume = resume_text.strip()

    if not cleaned_jd:
        return False, "Please paste a job description."

    if not cleaned_resume:
        return False, "Please upload a valid PDF resume with readable text."

    if len(cleaned_jd.split()) < 40:
        return False, "Job description is too short. Please provide more details."

    if len(cleaned_resume.split()) < 40:
        return False, "Resume text is too short. Please upload a complete resume."

    # Keep request size practical for model reliability and latency.
    if len(cleaned_jd) > 30000:
        return False, "Job description is too long. Please paste the most relevant sections only."

    if len(cleaned_resume) > 50000:
        return False, "Resume content is too long. Please upload a shorter resume version."

    return True, ""

