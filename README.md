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

## Investor Discovery

The discovery workflow lets you search for investor candidates, review them, and promote selected results directly into the CRM.  Source routing is controlled by `source_type` on each search — different adapters return different candidate pools with no changes to endpoints or service logic.

### Provider abstraction and registry

```
app/services/discovery_providers/
  base.py                    DiscoveryProvider protocol + CandidateRow dataclass
  registry.py                ProviderRegistry — maps source_type → provider instance
  mock_provider.py           Mock: 5 deterministic candidates across all regions (dev/test)
  manual_curated_provider.py ManualCurated: hand-curated fixture dataset by region/thesis
  seed_list_provider.py      SeedList: static seed pool from conference/press coverage
```

Real providers (Crunchbase, Apollo, LinkedIn, etc.) implement the `DiscoveryProvider` protocol and are registered in `registry.py`.  Nothing in route handlers or the service layer changes when a new provider is added.

The registry is provided via `get_discovery_provider_registry()` in `deps.py` and injected into `DiscoveryService`.  `source_type` on each `DiscoverySearch` controls which adapter is selected at run time.

### Supported source types

| `source_type` | Description |
|---------------|-------------|
| `mock` | Deterministic mock candidates for development and automated tests |
| `manual_curated` | Hand-curated internal fixture dataset organized by region and thesis |
| `seed_list` | Static seed pool from public conference lists and press coverage |

Unsupported `source_type` values are rejected with HTTP 422 at search creation time.  A `discovery.unsupported_source_rejected` EventLog entry is written.

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/discovery/sources` | List supported source types with display_name, description, active flag |
| `POST` | `/api/v1/discovery/searches` | Create a discovery search definition |
| `GET` | `/api/v1/discovery/searches` | List searches (filter by `campaign_id`, `status`) |
| `GET` | `/api/v1/discovery/searches/{id}` | Get one search |
| `POST` | `/api/v1/discovery/searches/{id}/run` | Execute search using the search's `source_type` provider |
| `GET` | `/api/v1/discovery/searches/{id}/results` | List results (filter by `review_status`, `country`, `region`) |
| `PATCH` | `/api/v1/discovery/results/{id}` | Update `review_status` or `notes` |
| `POST` | `/api/v1/discovery/results/{id}/promote` | Promote one result into CRM |
| `POST` | `/api/v1/discovery/searches/{id}/promote-selected` | Bulk-promote selected result IDs |

### Create and run a search

```json
POST /api/v1/discovery/searches
{
  "query_name": "MENA Fintech Seed",
  "campaign_id": "optional-uuid",
  "region": "MENA",
  "thesis": "fintech",
  "stage": "Seed",
  "source_type": "mock"
}
```

Then trigger the run:

```
POST /api/v1/discovery/searches/{search_id}/run
```

Response includes `new_results`, `duplicate_results`, and `total_results`.  Running the same search again skips already-stored results.

### Review workflow

Results start with `review_status: "new"`.  Supported transitions:

| Status | Meaning |
|--------|---------|
| `new` | Just discovered, not yet reviewed |
| `shortlisted` | Flagged for promotion |
| `rejected` | Discarded from this search |
| `promoted` | Pushed into the CRM (set automatically on promote) |

```
PATCH /api/v1/discovery/results/{result_id}
{ "review_status": "shortlisted" }
```

### Promote to CRM

Promotion converts a `DiscoveryResult` into an `Investor` (and optionally a `Lead`) using the existing intake/dedup pipeline:

- Dedup rules from `InvestorIntakeService` still apply (email → linkedin → website+name)
- If the parent search has a `campaign_id`, a `Lead` with `status: "sourced"` is created
- `DiscoveryResult.review_status` is set to `"promoted"` automatically

```
POST /api/v1/discovery/results/{result_id}/promote
```

Response:

```json
{
  "result_id": "uuid",
  "investor_status": "created",
  "investor_id": "uuid",
  "lead_status": "created",
  "lead_id": "uuid",
  "campaign_id": "uuid"
}
```

### Bulk promote

```
POST /api/v1/discovery/searches/{search_id}/promote-selected
{ "result_ids": ["uuid1", "uuid2"] }
```

Returns counts of `promoted` vs `skipped` and per-result details.  No "promote all" endpoint in V1 — selection is explicit.

### Event log entries

| Action | Trigger |
|--------|---------|
| `discovery.search_created` | Search record persisted |
| `discovery.search_run` | Provider executed, results stored |
| `discovery.result_reviewed` | `review_status` patched |
| `discovery.result_promoted` | Result pushed into CRM |
