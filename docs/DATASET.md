# Dataset Strategy

This project primarily works on **user-provided documents** rather than a fixed training dataset.

## Runtime Inputs
- Job description text pasted by user
- Resume PDF uploaded by user

## Optional Evaluation Dataset (Recommended)

To evaluate system quality during development, maintain a small curated local set:
- `sample_jobs/`: 10-20 real job descriptions across roles (software, data, product, etc.)
- `sample_resumes/`: 10-20 anonymized sample resumes in PDF
- `expected_notes/`: manual benchmark notes for match quality and keyword gaps

## Data Quality Guidelines
- Keep documents in English for baseline evaluation
- Remove personally identifiable information when possible
- Include varied experience levels (student, entry-level, mid-level)
- Include varied JD styles (short, long, keyword-heavy, narrative)

## Privacy Considerations
- Do not commit real user resumes
- Do not log full resume text in production logs
- Store API keys only in environment variables

