# Week 1 Overview - Smart ATS

## Week 1 Goal

Build a working end-to-end MVP that:
- accepts job description input
- accepts PDF resume upload
- extracts resume text
- calls Gemini with a robust prompt
- returns structured ATS analysis
- displays insights in Streamlit

## Completed Scope

1. **Architecture-aligned module design**
   - Input Module: validation of user inputs
   - Utility Module: PDF extraction (`PyPDF2`)
   - Processing Module: prompt engineering + Gemini API call + JSON normalization
   - Output Module: structured ATS report rendering in Streamlit

2. **Frontend implementation**
   - Streamlit layout with clear left/right workflow
   - Job description text area
   - Resume PDF uploader
   - "Analyze My Resume" action button
   - Spinner state and result panel

3. **Backend implementation**
   - Environment-based configuration loading
   - Strong prompt contract for deterministic JSON output
   - JSON extraction from raw model responses (including fenced output fallback)
   - Result normalization and guardrails

4. **Security and setup baseline**
   - `.env` support via `python-dotenv`
   - `.env.example` for onboarding
   - `.gitignore` update for secrets and caches
   - Reproducible dependency list in `requirements.txt`

## Week 1 Deliverables Checklist

- [x] Streamlit app boots locally
- [x] Upload + parse PDF resume
- [x] Job description input handling
- [x] Gemini integration and analysis execution
- [x] Structured report display (score, keywords, summary)
- [x] Project documentation and setup instructions

## Out of Scope for Week 1

- Persistent database and analytics
- Multi-language processing
- Live resume editor with real-time scoring
- User authentication and account storage
- Automated model quality benchmarking

