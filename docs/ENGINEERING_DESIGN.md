# Engineering Design

## System Architecture

The Smart ATS application follows a modular Python architecture:

- **User Interface (Streamlit)**
  - Captures job description and PDF resume upload
  - Displays final ATS analysis in a structured report

- **Backend System (Python)**
  - **Input Module**: validates user-provided text content
  - **Utility Module**: extracts text from uploaded PDF resumes
  - **Processing Module**: prompt engineering, Gemini API orchestration, JSON parsing
  - **Output Module**: transforms structured result to user-facing report widgets

- **External Services**
  - **Google Gemini model** for semantic comparison, scoring, and rewriting

## Data Flow

1. User submits job description and resume via Streamlit.
2. Resume PDF bytes are converted into plain text.
3. Processing module builds strict JSON prompt with both documents.
4. Gemini returns analysis payload.
5. Payload is normalized and rendered as ATS report.

## Design Decisions

- **Python-only stack** for fast student-friendly development.
- **Prompt contract with fixed schema** to reduce output ambiguity.
- **Type normalization** to guard UI from malformed model responses.
- **Environment-based secrets** to keep API keys out of source code.

## Key Risks and Mitigations

- **Risk: Non-JSON model outputs**
  - Mitigation: fenced JSON extraction and fallback brace parsing
- **Risk: Poor quality PDF extraction**
  - Mitigation: input length validation and user warnings
- **Risk: Prompt drift**
  - Mitigation: explicit schema instructions and deterministic output rules

