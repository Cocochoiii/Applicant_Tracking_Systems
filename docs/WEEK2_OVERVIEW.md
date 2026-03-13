# Week 2 Overview - Reliability and Analysis Quality

## Week 2 Goal

Improve analysis quality and robustness while preserving the Week 1 architecture.

## Implemented Enhancements

1. **Prompt Quality + Scoring Rubric**
   - Added an explicit weighted scoring rubric in the Gemini prompt:
     - Core skills/tools: 45%
     - Relevant experience alignment: 30%
     - Education/certification fit: 15%
     - Domain/context alignment: 10%
   - Added strict instructions for concrete ATS-relevant keyword outputs.

2. **Stricter JSON Schema Enforcement**
   - Added required schema map for all output keys.
   - Added coercion and fallback defaults for missing or invalid fields.
   - Kept parsing protections for fenced or noisy model output.

3. **Improved Missing Keyword Reliability**
   - Added deterministic keyword extraction from job descriptions.
   - Added resume keyword coverage inference as a quality fallback.
   - Blended model keyword extraction with deterministic inference.
   - Removed matched/missing overlap after merge and deduplication.

4. **Unsupported PDF/Error Handling**
   - Added robust PDF parsing error messages for:
     - empty file
     - corrupted/invalid PDF
     - encrypted PDF
     - image-only/no-readable-text PDF
   - Added user-facing upload guidance in the Streamlit UI.

## Week 2 Acceptance Checklist

- [x] Prompt includes a transparent scoring rubric
- [x] Result parser enforces required schema keys
- [x] Keyword gap output has deterministic fallback logic
- [x] Unsupported or low-quality PDFs produce actionable errors
- [x] Streamlit app flow remains clean and user-friendly

