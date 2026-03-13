# Week 5 Overview - Performance and Cost Optimization

## Week 5 Goal

Improve latency, reduce repeated API cost, and add model/runtime controls for tuning quality vs speed.

## Implemented Work

1. **Response Caching for Repeated Inputs**
   - Added LRU caching for model payload calls in `processing_module`.
   - Cache key includes job description, resume text, API key, model, temperature, and prompt-token limit.
   - Added `cache_stats()` for visibility into hit/miss behavior.

2. **Token-Aware Prompt Compression**
   - Added estimated token calculation (chars/4 heuristic).
   - Added compression pipeline for very long JD/resume text to stay within prompt budgets.
   - Compression prioritizes high-signal lines (requirements, skills, qualifications, tools, projects, education).

3. **Configurable Model and Temperature Controls**
   - Added environment config support:
     - `GEMINI_TEMPERATURE`
     - `MAX_PROMPT_TOKENS`
   - Added UI controls for:
     - model name
     - temperature
     - max prompt tokens

4. **Runtime Benchmarking and Latency Visibility**
   - Added `AnalysisMeta` with:
     - cache hit flag
     - latency (ms)
     - estimated prompt tokens
     - compression flags
   - Added Streamlit benchmark section displaying all these metrics after each run.

5. **Test Coverage for Week 5 Features**
   - Added compression behavior unit test.
   - Added integration test validating cache-hit behavior for repeated inputs.

## Week 5 Acceptance Checklist

- [x] Add response caching for repeated inputs
- [x] Add token-aware prompt compression
- [x] Add configurable model and temperature controls
- [x] Benchmark runtime and improve latency visibility

