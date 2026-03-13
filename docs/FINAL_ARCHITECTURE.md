# Final Architecture

## High-Level Components

- **Streamlit UI (`app.py`)**
  - User onboarding and workflow controls
  - Job description input + multi-resume upload
  - Role template and language selectors
  - Analysis report rendering + comparative view
  - Performance and health visibility

- **Core Backend Modules (`src/smart_ats/`)**
  - `input_module.py`: request validation
  - `utility_module.py`: PDF text extraction and error handling
  - `processing_module.py`: prompt building, Gemini calls, JSON normalization, caching, compression, telemetry metadata
  - `output_module.py`: rich result rendering and exports
  - `config.py`: environment-aware configuration loading
  - `health.py`: runtime health checks
  - `observability.py`: logging and telemetry events

- **External Service**
  - Google Gemini model API for semantic resume-job analysis

## Data Flow

1. User submits job description and one or more resume PDFs.
2. PDFs are parsed to text and validated.
3. Processing layer builds a role/language-aware prompt.
4. Token-aware compression is applied when necessary.
5. Request is sent to Gemini (or served from cache for repeat inputs).
6. JSON response is parsed, normalized, and enriched with deterministic keyword coverage.
7. UI shows detailed report, benchmark metrics, and comparative ranking.

## Reliability and Operations

- API and parsing failures wrapped with user-safe errors.
- Runtime health panel + script-based healthcheck.
- Environment-specific settings for development/staging/production.
- Structured telemetry for app start and analysis outcomes.

