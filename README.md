# Smart Applicant Tracking Systems (ATS)

AI-powered Streamlit application that compares a resume against a job description and returns:
- ATS match percentage
- matched and missing keywords
- strengths and risks
- AI-generated improved profile summary
- actionable next steps

Week 2 reliability improvements include:
- weighted ATS scoring rubric in prompt
- strict schema coercion for model JSON output
- deterministic keyword-gap fallback logic
- robust unsupported/corrupted PDF error handling

Week 3 UX/report clarity improvements include:
- score band indicators (strong/moderate/low match)
- prioritized missing keyword gaps
- expandable detailed report sections
- copy-friendly outputs and downloadable TXT/JSON reports

Week 4 quality assurance improvements include:
- automated unit and integration tests with `pytest`
- mocked Gemini response fixtures for deterministic testing
- stronger API/JSON failure handling via `ATSAnalysisError`

Week 5 performance and cost improvements include:
- in-memory response caching for repeated analyses
- token-aware prompt compression for long inputs
- configurable model, temperature, and prompt-token limits
- runtime benchmark metrics (latency, cache-hit, estimated tokens, compression flags)

Week 6 feature expansion includes:
- phase-1 multi-language analysis output
- role-based ATS prompt templates
- comparative scoring across multiple uploaded resumes
- maintained export options for TXT/JSON reports

Week 7 deployment/monitoring improvements include:
- Docker-based cloud deployment packaging
- runtime health checks and in-app health panel
- structured telemetry/logging events
- environment-specific config loading for development/staging/production

Week 8 finalization and showcase improvements include:
- acceptance testing report and final readiness verification
- polished onboarding messaging and sample JD quick-start flow
- finalized architecture/user documentation
- prepared demo script and final project report

## Tech Stack

- Python
- Streamlit (UI)
- Google Gemini (LLM analysis)
- PyPDF2 (PDF text extraction)
- python-dotenv (secure env loading)

## Project Structure

```text
.
├── app.py
├── requirements.txt
├── .env.example
├── docs
│   ├── WEEK1_OVERVIEW.md
│   ├── ENGINEERING_DESIGN.md
│   └── EIGHT_WEEK_PLAN.md
└── src
    └── smart_ats
        ├── __init__.py
        ├── config.py
        ├── input_module.py
        ├── models.py
        ├── output_module.py
        ├── processing_module.py
        └── utility_module.py
```

## Setup

1. Create and activate a virtual environment:
   - `python3 -m venv .venv`
   - `source .venv/bin/activate`
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Create environment file:
   - `cp .env.example .env`
4. Add your Google API key in `.env`:
   - `GOOGLE_API_KEY=...`
   - Optional tuning:
     - `GEMINI_MODEL=gemini-1.5-pro`
     - `GEMINI_TEMPERATURE=0.1`
     - `MAX_PROMPT_TOKENS=4500`
     - `APP_ENV=development|staging|production`
     - `LOG_LEVEL=INFO`
     - `LOG_JSON=false`
5. Run app:
   - `streamlit run app.py`

## Week 6 Usage Notes

- Upload one or more resume PDFs for a single job description.
- Pick an analysis language and role template before running.
- Select one primary resume for detailed report output.
- Review the comparative table to identify the best-performing resume version.

## Deployment

- Build Docker image:
  - `docker build -t smart-ats:latest .`
- Run container:
  - `docker run --rm -p 8501:8501 --env-file .env.production -e APP_ENV=production smart-ats:latest`
- See `docs/DEPLOYMENT_RUNBOOK.md` for full runbook.

## Week 8 Final Artifacts

- Acceptance: `docs/ACCEPTANCE_TEST_REPORT_WEEK8.md`
- Final architecture: `docs/FINAL_ARCHITECTURE.md`
- User guide: `docs/USER_GUIDE.md`
- Demo script: `docs/DEMO_SCRIPT.md`
- Final report: `docs/FINAL_PROJECT_REPORT.md`

## Tests

- Run all tests:
  - `python3 -m pytest -q`

## How It Works

1. User pastes job description and uploads resume PDF.
2. `utility_module` extracts resume text with PyPDF2.
3. `processing_module` sends a structured prompt to Gemini.
4. Gemini returns JSON analysis.
5. `output_module` renders score, gaps, and suggestions.

## Security Notes

- API keys are loaded from environment variables.
- No API keys are exposed in the frontend.
- This baseline version processes text in-memory during the session.

