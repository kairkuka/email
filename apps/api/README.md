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

## CRM Endpoints

### Campaigns

| Method | Path                            | Description                  |
|--------|---------------------------------|------------------------------|
| POST   | /api/v1/campaigns               | Create campaign               |
| GET    | /api/v1/campaigns               | List (filter: status/region/country) |
| GET    | /api/v1/campaigns/{id}          | Get by id                     |
| PATCH  | /api/v1/campaigns/{id}          | Partial update                |
| DELETE | /api/v1/campaigns/{id}          | Delete (409 if leads exist)   |

### Investors

| Method | Path                            | Description                  |
|--------|---------------------------------|------------------------------|
| POST   | /api/v1/investors               | Create investor               |
| GET    | /api/v1/investors               | List (filter: country/region/source/confidence/name search) |
| GET    | /api/v1/investors/{id}          | Get by id                     |
| PATCH  | /api/v1/investors/{id}          | Partial update                |
| DELETE | /api/v1/investors/{id}          | Delete (409 if leads exist)   |

### Leads

| Method | Path                            | Description                  |
|--------|---------------------------------|------------------------------|
| POST   | /api/v1/leads                   | Create (validates campaign_id + investor_id) |
| GET    | /api/v1/leads                   | List (filter: campaign_id/investor_id/status/owner) |
| GET    | /api/v1/leads/{id}              | Get by id (includes campaign + investor refs) |
| PATCH  | /api/v1/leads/{id}              | Partial update                |
| DELETE | /api/v1/leads/{id}              | Delete (409 if drafts/messages exist) |

### Drafts

| Method | Path                            | Description                  |
|--------|---------------------------------|------------------------------|
| POST   | /api/v1/drafts                  | Create draft (validates lead_id) |
| GET    | /api/v1/drafts                  | List (filter: lead_id/approval_status) |
| GET    | /api/v1/drafts/{id}             | Get by id                     |
| PATCH  | /api/v1/drafts/{id}             | Partial update (subject/body/variant/approval_status) |
| POST   | /api/v1/drafts/{id}/send        | Send via Outlook; returns SendResponse |

The send endpoint requires the draft to have both `subject` and `body` set, and the linked investor to have a `contact_email`. Sending marks the draft `approval_status="sent"` and the lead `status="sent"`. All DB changes are committed atomically after the provider call.

> **V1 constraint:** A single sender mailbox is used for all outbound emails. Configure `MICROSOFT_SENDER_EMAIL` to the mailbox identity. Reply sync and multi-sender support are out of scope for V1.

### Messages (read-only)

| Method | Path                            | Description                  |
|--------|---------------------------------|------------------------------|
| GET    | /api/v1/messages                | List (filter: lead_id)        |
| GET    | /api/v1/messages/{id}           | Get by id                     |

### System

| Method | Path              | Description              |
|--------|-------------------|--------------------------|
| GET    | /health           | Root health check        |
| GET    | /api/v1/health    | Versioned health check   |
| GET    | /docs             | Swagger UI (dev only)    |

### Pagination

All list endpoints support `?limit=50&offset=0` (limit max: 500). Response shape:

```json
{ "items": [...], "total": 42, "limit": 50, "offset": 0 }
```

## Example cURL Commands

```bash
# Create a campaign
curl -s -X POST http://localhost:8000/api/v1/campaigns \
  -H "Content-Type: application/json" \
  -d '{"name":"EU Seed Round","region":"Europe","status":"active","send_cap_daily":10}'

# List campaigns filtered by status
curl -s "http://localhost:8000/api/v1/campaigns?status=active&limit=10"

# Get a campaign
curl -s http://localhost:8000/api/v1/campaigns/<id>

# Patch a campaign
curl -s -X PATCH http://localhost:8000/api/v1/campaigns/<id> \
  -H "Content-Type: application/json" \
  -d '{"status":"paused"}'

# Create an investor
curl -s -X POST http://localhost:8000/api/v1/investors \
  -H "Content-Type: application/json" \
  -d '{"investor_name":"Acme VC","person_name":"Jane Doe","contact_email":"jane@acme.vc","thesis_tags":["b2b-saas"]}'

# Search investors by name
curl -s "http://localhost:8000/api/v1/investors?investor_name=acme"

# Create a lead
curl -s -X POST http://localhost:8000/api/v1/leads \
  -H "Content-Type: application/json" \
  -d '{"campaign_id":"<campaign_id>","investor_id":"<investor_id>","fit_score":0.9}'

# List leads for a campaign
curl -s "http://localhost:8000/api/v1/leads?campaign_id=<campaign_id>"
```

## Database

SQLite is used locally. The DB file is created at `data/dev.db` (gitignored).

Configure via `APP_DATABASE_URL` in `.env`.

### Run migrations

```bash
alembic upgrade head       # apply all pending
alembic current            # show current revision
alembic history            # show full history
```

### Create a new migration

```bash
alembic revision --autogenerate -m "describe_your_change"
alembic upgrade head
```

### Rollback

```bash
alembic downgrade -1       # roll back one step
alembic downgrade base     # roll back to empty DB
```

## Tests

```bash
pytest                          # all tests
pytest -v                       # verbose
pytest tests/test_api_campaigns.py  # campaign API tests only
pytest tests/test_api_investors.py  # investor API tests only
pytest tests/test_api_leads.py      # lead API tests only
pytest tests/test_api_drafts.py     # draft + send + message tests only
pytest tests/test_db.py             # DB smoke tests only
```

The draft send tests use a mocked `MailProvider` injected via `app.dependency_overrides[get_mail_provider]`. No real network calls are made.

## Project Structure

```
app/
  api/v1/
    deps.py         Pagination + get_mail_provider/get_mail_service dependencies
    campaigns.py    Campaign CRUD endpoints
    investors.py    Investor CRUD endpoints
    leads.py        Lead CRUD endpoints
    drafts.py       Draft CRUD + send endpoint
    messages.py     Message read endpoints
    router.py       Main v1 router (includes all above)
  core/             Config, logging
  db/
    base.py         SQLAlchemy DeclarativeBase
    session.py      Engine + SessionLocal + get_db()
  models/           ORM models (Campaign, Investor, Lead, Draft, Message, EventLog)
  schemas/
    common.py       Page[T] generic response
    campaign.py     CampaignCreate / Read / Update
    investor.py     InvestorCreate / Read / Update
    lead.py         LeadCreate / Read / Update + nested refs
    draft.py        DraftCreate / Read / Update
    message.py      MessageRead + SendResponse
  services/
    mail_service.py         MailService orchestrator (validate → send → persist)
    mail_providers/
      base.py               MailProvider protocol + SendResult + ProviderError
      microsoft_graph.py    GraphMailProvider (OAuth2 client-credentials + two-step send)
  main.py           FastAPI app entrypoint
migrations/         Alembic migration scripts
tests/
  conftest.py       In-memory test DB + TestClient setup
  test_api_campaigns.py
  test_api_investors.py
  test_api_leads.py
  test_api_drafts.py  Draft CRUD + send + message tests (mocked provider)
  test_db.py        ORM smoke tests
  test_health.py
```

## Lint / Type Check

```bash
ruff check .
mypy app/
```

## Environment Variables

| Variable                      | Default                              | Description                            |
|-------------------------------|--------------------------------------|----------------------------------------|
| `APP_ENV`                     | `development`                        | Environment name                       |
| `APP_HOST`                    | `0.0.0.0`                            | Bind host                              |
| `APP_PORT`                    | `8000`                               | Bind port                              |
| `APP_LOG_LEVEL`               | `INFO`                               | Log level                              |
| `APP_CORS_ORIGINS`            | `http://localhost:3000`              | Comma-separated CORS                   |
| `APP_DATABASE_URL`            | `sqlite:///./data/dev.db`            | SQLAlchemy DB URL                      |
| `MICROSOFT_TENANT_ID`         | —                                    | Azure AD tenant (required for send)    |
| `MICROSOFT_CLIENT_ID`         | —                                    | App registration client ID             |
| `MICROSOFT_CLIENT_SECRET`     | —                                    | App registration client secret         |
| `MICROSOFT_SENDER_EMAIL`      | —                                    | Mailbox address used as sender (V1 single mailbox) |
| `MICROSOFT_AUTHORITY_URL`     | `https://login.microsoftonline.com`  | OAuth2 authority base URL              |
| `MICROSOFT_GRAPH_BASE_URL`    | `https://graph.microsoft.com/v1.0`   | Graph API base URL                     |

Each Microsoft variable is also accepted with the `APP_` prefix (e.g. `APP_MICROSOFT_TENANT_ID`).
