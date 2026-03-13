# Deployment Runbook

## 1) Prerequisites

- Docker installed
- Valid Google API key
- Project root contains `.env` (or env-specific variant)

## 2) Environment Setup

Choose one environment example and copy it:

- Development: `cp .env.development.example .env.development`
- Staging: `cp .env.staging.example .env.staging`
- Production: `cp .env.production.example .env.production`

Set active environment:

- `export APP_ENV=production` (or `staging` / `development`)

## 3) Build Container Image

From project root:

- `docker build -t smart-ats:latest .`

## 4) Run Container

- `docker run --rm -p 8501:8501 --env-file .env.production -e APP_ENV=production smart-ats:latest`

Open:

- `http://localhost:8501`

## 5) Health Checks

- Docker health check runs automatically using `scripts/healthcheck.py`.
- In app UI, open **System Health** expander for runtime status.

## 6) Logging

- Configure via env:
  - `LOG_LEVEL` (`DEBUG`, `INFO`, `WARNING`, `ERROR`)
  - `LOG_JSON` (`true` or `false`)
- App emits baseline events for startup and analysis outcome.

## 7) Troubleshooting

- **App says missing API key**
  - Ensure `GOOGLE_API_KEY` exists in active env file.
- **Container unhealthy**
  - Check `docker logs <container_id>`.
  - Verify `APP_ENV` and env-file values.
- **Model call failures**
  - Check network egress and API key validity.
  - Retry with same input to confirm transient failure.

## 8) Rollback Guidance

- Keep prior image tags (for example `smart-ats:week6`).
- To rollback, run the previous stable tag with the same env file.

