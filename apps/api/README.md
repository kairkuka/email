# Investor Outreach API

FastAPI backend for the Investor Outreach CRM.

## Quick Start

```bash
# From repo root
make dev-api

# Or manually
cd apps/api
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Root health check |
| GET | /api/v1/health | Versioned health check |
| GET | /docs | Swagger UI (dev only) |

## Tests

```bash
pytest
```

## Lint / Type Check

```bash
ruff check .
mypy app/
```
