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

## Investor Import

Bulk-import investors (and optionally add them as leads to a campaign) via a single JSON endpoint.

### `POST /api/v1/investors/import`

**Request body**

```json
{
  "rows": [
    {
      "investor_name": "Example Fund",
      "person_name": "Jane Smith",
      "contact_email": "jane@example.com",
      "region": "MENA",
      "website": "https://example.com",
      "linkedin_url": "https://linkedin.com/company/example",
      "thesis_tags": "b2b-saas, fintech",
      "stage_focus": "Series A",
      "country": "UAE",
      "source": "manual",
      "notes": "Met at conference"
    }
  ],
  "campaign_id": "optional-campaign-uuid",
  "dry_run": false
}
```

**Normalization rules applied to each row:**
- `investor_name`, `person_name`, etc. — leading/trailing whitespace stripped; blank strings become `null`
- `contact_email` — lowercased
- `website`, `linkedin_url` — trailing slashes stripped
- `region` — mapped to canonical key (`mena` → `MENA`, `sea` → `Southeast Asia`, `eu` → `Europe`, `usa` → `US`, etc.)
- `thesis_tags` — accepts a comma-separated string (`"b2b-saas, fintech"`) or a JSON list (`["b2b-saas","fintech"]`)
- Extra fields in each row are silently ignored

**Deduplication (V1 — exact match only):**

1. `contact_email` (case-insensitive)
2. `linkedin_url` (case-insensitive)
3. `website` + `investor_name` (both case-insensitive)

Duplicates within the same request batch are also detected. Duplicate investors are never updated — their existing record is returned.

**Campaign intake:** When `campaign_id` is provided, a `Lead` with `status="sourced"` is created for each new investor. If the investor already has a lead in that campaign the lead row is skipped.

**Dry run:** Set `"dry_run": true` to run normalization and deduplication analysis without persisting any data. The response describes what *would* be created.

**Response** — `InvestorImportSummary`

```json
{
  "total_rows": 2,
  "created_investors": 1,
  "duplicate_investors": 1,
  "created_leads": 1,
  "skipped_leads": 0,
  "errors": 0,
  "dry_run": false,
  "rows": [
    {
      "row_index": 0,
      "investor_name": "Example Fund",
      "investor_status": "created",
      "investor_id": "uuid",
      "duplicate_of": null,
      "lead_status": "created",
      "lead_id": "uuid",
      "error": null
    }
  ]
}
```

`investor_status` is one of `"created"` | `"duplicate"` | `"error"`.
`lead_status` is one of `"created"` | `"skipped"` | `null` (when no `campaign_id` was provided).
