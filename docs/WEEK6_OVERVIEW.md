# Week 6 Overview - Feature Expansion

## Week 6 Goal

Deliver feature expansion for broader usability and role-specific relevance.

## Implemented Work

1. **Multi-Language Support (Phase 1)**
   - Added selectable analysis languages in UI:
     - English
     - Spanish
     - French
     - German
     - Vietnamese
   - Prompt now instructs Gemini to generate feedback fields in selected language while keeping JSON schema keys stable in English.

2. **Role-Based Prompt Templates**
   - Added role templates in processing layer:
     - `general`
     - `software_engineer`
     - `data_scientist`
     - `product_manager`
   - Prompt automatically injects role-specific analysis priorities.

3. **Comparative Analysis Across Multiple Resumes**
   - UI now supports uploading multiple resumes in one run.
   - User can select one "primary resume" for full detailed report.
   - App analyzes all uploaded resumes against the same JD and shows a ranked comparison table:
     - match percentage
     - missing keyword count
     - latency
     - cache hit status
   - Highlights the best-performing resume for that role.

4. **Export Support**
   - Existing Week 3 exports remain available for detailed report output:
     - TXT report
     - JSON report

5. **Week 6 Test Coverage**
   - Added unit test for role/language prompt construction.
   - Extended integration test to verify language/role propagation and cache behavior.

## Week 6 Acceptance Checklist

- [x] Add multi-language analysis option (phase 1)
- [x] Add role-based templates for prompts
- [x] Add export to JSON/TXT report
- [x] Add comparative analysis across multiple resumes

