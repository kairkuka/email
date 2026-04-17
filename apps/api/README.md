# Investor Outreach API

FastAPI backend for the Investor Outreach CRM.

## Quick Start

```bash
# From repo root
make dev-api

# Or manually:
cd apps/api
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Endpoints

| Method | Path              | Description              |
|--------|-------------------|--------------------------|
| GET    | /health           | Root health check        |
| GET    | /api/v1/health    | Versioned health check   |
| GET    | /docs             | Swagger UI (dev only)    |

## Database

SQLite is used locally. The DB file is created at `data/dev.db` (gitignored).

Configure via `APP_DATABASE_URL` in `.env`.

### Run migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Check current migration state
alembic current

# View migration history
alembic history
```

### Create a new migration

After modifying or adding models in `app/models/`:

```bash
alembic revision --autogenerate -m "describe_your_change"
alembic upgrade head
```

### Rollback

```bash
# Roll back one step
alembic downgrade -1

# Roll back to empty DB
alembic downgrade base
```

## Project Structure

```
app/
  api/v1/         API route handlers
  core/           Config, logging
  db/
    base.py       SQLAlchemy DeclarativeBase
    session.py    Engine + SessionLocal + get_db()
  models/         ORM models (Campaign, Investor, Lead, Draft, Message, EventLog)
  schemas/        Pydantic request/response schemas
  services/       Business logic (future)
  main.py         FastAPI app entrypoint
migrations/       Alembic migration scripts
  versions/       Individual migration files
tests/
```

## Tests

```bash
pytest
pytest -v                # verbose
pytest tests/test_db.py  # DB smoke tests only
```

## Lint / Type Check

```bash
ruff check .
mypy app/
```

## Environment Variables

All variables use the `APP_` prefix:

| Variable             | Default                       | Description            |
|----------------------|-------------------------------|------------------------|
| `APP_ENV`            | `development`                 | Environment name       |
| `APP_HOST`           | `0.0.0.0`                     | Bind host              |
| `APP_PORT`           | `8000`                        | Bind port              |
| `APP_LOG_LEVEL`      | `INFO`                        | Log level              |
| `APP_CORS_ORIGINS`   | `http://localhost:3000`       | Comma-separated CORS   |
| `APP_DATABASE_URL`   | `sqlite:///./data/dev.db`     | SQLAlchemy DB URL      |
