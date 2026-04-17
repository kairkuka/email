# Investor Outreach CRM

Monorepo for the Investor Outreach CRM + Outlook Outreach Engine.

## Structure

```
apps/
  api/   FastAPI backend
  web/   Next.js frontend
infra/   Infrastructure config (future)
scripts/ Dev/CI helper scripts
```

## Prerequisites

- Python 3.11+
- Node.js 20+
- npm 10+

## Local Development

### 1. Install dependencies

```bash
make install
```

### 2. Configure environment

```bash
cp apps/api/.env.example apps/api/.env
cp apps/web/.env.example apps/web/.env.local
```

### 3. Start API (terminal 1)

```bash
make dev-api
# → http://localhost:8000
# → http://localhost:8000/docs  (Swagger UI)
# → http://localhost:8000/health
```

### 4. Start Web (terminal 2)

```bash
make dev-web
# → http://localhost:3000
```

## Available Commands

| Command | Description |
|---------|-------------|
| `make install` | Install all dependencies |
| `make dev-api` | Start backend with hot reload |
| `make dev-web` | Start frontend with hot reload |
| `make test-api` | Run backend tests |
| `make lint-web` | Lint frontend |
| `make typecheck-web` | TypeScript type check |

## Health Checks

| URL | Description |
|-----|-------------|
| `GET /health` | Root health check |
| `GET /api/v1/health` | Versioned health check |
