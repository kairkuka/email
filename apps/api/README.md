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
| POST   | /api/v1/leads                         | Create (validates campaign_id + investor_id) |
| GET    | /api/v1/leads                         | List (filter: campaign_id/investor_id/status/owner) |
| GET    | /api/v1/leads/{id}                    | Get by id (includes campaign + investor refs) |
| PATCH  | /api/v1/leads/{id}                    | Partial update                |
| DELETE | /api/v1/leads/{id}                    | Delete (409 if drafts/messages exist) |
| POST   | /api/v1/leads/{id}/score              | Enrich fit_reason with region-aware scoring context |
| POST   | /api/v1/leads/score-batch             | Batch-enrich fit_reason for a list of lead IDs |
| POST   | /api/v1/leads/{id}/generate-draft     | Generate and persist a pending Draft from region playbook |
| GET    | /api/v1/leads/{id}/draft-preview      | Preview draft content without persisting |
| GET    | /api/v1/leads/{id}/detail             | Extended read with counts, region key, and latest next-action |

**Lead scoring** (, ) enriches  with the campaign region's scoring context from . The  field is always preserved as-is (user-provided). Scoring is idempotent: re-scoring a lead that already has region context will not double-append.

**Draft generation** () calls  with the campaign's region playbook, persists the result as a  with  and . Multiple drafts per lead are allowed — the caller chooses which to approve and send.

> **V1 rule:** Draft generation is fully template/playbook-based (no LLM). Content is deterministic string assembly from playbook fields.

**Draft preview** () generates subject/body using the same pipeline but does not persist a Draft row.

**Lead detail** () returns the standard lead fields plus: region_key, draft_count, outbound_count, inbound_count, active_sequence_state_id, and latest_next_action from the most recent classified inbound reply.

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

### Reply Sync

| Method | Path                            | Description                                             |
|--------|---------------------------------|---------------------------------------------------------|
| POST   | /api/v1/mail/sync-replies       | Fetch inbox, match replies to leads, persist, classify   |

Query param: `?max_results=50` (default 50).  
Response: `{ fetched_count, matched_count, unmatched_count, created_count }`.  
Idempotent — already-synced messages (same `provider_message_id`) are skipped.

> **V1 matching (conservative):**
> 1. Exact `provider_thread_id` match against an existing outbound `Message` row.
> 2. Fallback: `from_email` matches the investor's `contact_email`, and there is exactly one active (`sent` or `contacted`) lead for that investor.
> 3. Otherwise: message is stored unmatched (`lead_id=null`) for manual review.

### Replies (inbound messages)

| Method | Path                            | Description                                             |
|--------|---------------------------------|---------------------------------------------------------|
| GET    | /api/v1/replies                 | List inbound messages (filter: lead_id, classification, matched) |
| GET    | /api/v1/replies/{id}            | Detail — includes matched lead ref + next_action suggestion |

Filters: `?lead_id=…`, `?classification=interested`, `?matched=true|false`.

#### Classification labels

| Label            | Meaning                                        |
|------------------|------------------------------------------------|
| `interested`     | Positive reply, wants to meet or learn more    |
| `ask_for_deck`   | Requests pitch deck / materials                |
| `ask_for_data_room` | Requests financials / data room / DD       |
| `maybe_later`    | Soft pass, asks to reconnect later             |
| `redirect`       | Refers to another contact at the firm          |
| `pass`           | Hard pass, not investing                       |
| `bounced`        | Delivery failure / auto-reply bounce           |
| `unclear`        | None matched — needs manual review             |

#### Next-action suggestions (returned in `GET /replies/{id}`)

| Classification     | `action_type`       | `suggested_status` |
|--------------------|---------------------|--------------------|
| `interested`       | `schedule_meeting`  | `replied`          |
| `ask_for_deck`     | `send_deck`         | `replied`          |
| `ask_for_data_room`| `send_data_room`    | `replied`          |
| `maybe_later`      | `set_revisit`       | `replied`          |
| `redirect`         | `update_contact`    | `replied`          |
| `pass`             | `close_lead`        | `rejected`         |
| `bounced`          | `mark_bounced`      | `bounced`          |
| `unclear`          | `review_manually`   | `replied`          |

### Sequences

Sequences automate multi-step outreach follow-ups. A **SequenceTemplate** holds an ordered list of **SequenceStep** records. Enrolling a lead creates a **LeadSequenceState** that tracks position and schedule.

> **V1 rule:** Sequences generate `approval_status="pending"` drafts only. No message is ever sent without explicit human approval via `POST /drafts/{id}/send`.

#### Stop rules — sequence halts automatically when lead status is any of:
`replied`, `interested`, `pass`, `bounced`, `do_not_contact`, `rejected`

#### Sequence template endpoints

| Method | Path                                  | Description                                        |
|--------|---------------------------------------|----------------------------------------------------|
| POST   | /api/v1/sequences                     | Create template                                    |
| GET    | /api/v1/sequences                     | List templates (filter: is_active)                 |
| GET    | /api/v1/sequences/{id}                | Get template by id                                 |
| PATCH  | /api/v1/sequences/{id}                | Partial update                                     |
| DELETE | /api/v1/sequences/{id}                | Delete (409 if active enrollments exist)           |
| POST   | /api/v1/sequences/{id}/steps          | Add a step to a template                           |
| GET    | /api/v1/sequences/{id}/steps          | List steps (ordered by step_order)                 |
| POST   | /api/v1/sequences/run-due             | Process all due states — creates pending drafts    |

#### Step management

| Method | Path                                  | Description                                        |
|--------|---------------------------------------|----------------------------------------------------|
| PATCH  | /api/v1/sequence-steps/{step_id}      | Update step (subject/body/delay/active)            |
| DELETE | /api/v1/sequence-steps/{step_id}      | Delete step                                        |

#### Enrollment & state control

| Method | Path                                          | Description                                         |
|--------|-----------------------------------------------|-----------------------------------------------------|
| POST   | /api/v1/leads/{lead_id}/sequence-enrollment   | Enroll lead (`start_now=true` fires immediately)    |
| GET    | /api/v1/lead-sequences/{state_id}             | Get enrollment state                               |
| POST   | /api/v1/lead-sequences/{state_id}/pause       | Pause (409 if not active)                          |
| POST   | /api/v1/lead-sequences/{state_id}/resume      | Resume (409 if not paused)                         |
| POST   | /api/v1/lead-sequences/{state_id}/stop        | Manual stop (`stopped_reason="manual"`)            |

`POST /sequences/run-due` returns `{ processed_count, draft_created_count, skipped_count, stopped_count }`.  
Sending an approved draft (`POST /drafts/{id}/send`) automatically advances the sequence to the next step (or marks it `completed` if no further active steps remain). Each transition writes an `EventLog` entry.

### Region Playbooks

Region playbooks store tone, opening style, proof points, and CTA guidance for a specific geographic region. A campaign's `region` field selects the matching playbook automatically when generating draft content.

**Supported regions:** `MENA`, `Southeast Asia`, `Central Asia`, `Europe`, `US`

V1 rule: only one active playbook per `region_key` is allowed at a time.

#### How campaign region affects draft generation

When a lead's campaign has a non-null `region`, the draft generator looks up the active playbook for that region. If a match is found, the generated subject/body incorporates the playbook's tone, opening style, proof points, and CTA style. If no active playbook exists for the region, a neutral fallback template is used instead.

#### Endpoints

| Method | Path                                          | Description                                            |
|--------|-----------------------------------------------|--------------------------------------------------------|
| POST   | /api/v1/region-playbooks                      | Create playbook (validates region_key)                 |
| GET    | /api/v1/region-playbooks                      | List playbooks (filter: region_key, is_active)         |
| GET    | /api/v1/region-playbooks/{id}                 | Get by id                                              |
| GET    | /api/v1/region-playbooks/by-key/{region_key}  | Get active playbook by region key                      |
| PATCH  | /api/v1/region-playbooks/{id}                 | Update (409 if activating conflicts with existing)     |
| DELETE | /api/v1/region-playbooks/{id}                 | Delete playbook                                        |
| POST   | /api/v1/region-playbooks/preview-draft        | Preview region-aware draft without sending             |

#### Preview endpoint

`POST /api/v1/region-playbooks/preview-draft` generates a draft using the active playbook for the given region without persisting anything. Input accepts `region_key` plus optional `lead_id` (to pull campaign/investor context from DB) or inline `investor_name` / `person_name` / `campaign_name`. Returns subject, body, and applied playbook summary.

#### Region-aware scoring

`RegionScoringHelper.enrich_fit_reason(base_reason, region_key)` appends region-specific scoring context to a lead's fit_reason. Each region has distinct key signals:
- **MENA:** institutional trust, relationship signals, regional relevance
- **Southeast Asia:** traction data, expansion relevance, scalability
- **Central Asia:** regional knowledge, local partnerships, cross-border potential
- **Europe:** GDPR compliance, enterprise readiness, unit economics
- **US:** market size, competitive differentiation, growth velocity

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
pytest tests/test_api_replies.py    # reply sync + classification + reply read tests
pytest tests/test_api_sequences.py  # sequence builder + scheduler + enrollment tests
pytest tests/test_api_region_playbooks.py  # region playbooks + draft generation + scoring tests
pytest tests/test_api_lead_intelligence.py    # lead scoring, generate-draft, preview, detail tests
pytest tests/test_db.py             # DB smoke tests only
```

All provider-touching tests inject a mock via `app.dependency_overrides[get_mail_provider]`. No real Microsoft Graph calls are made.

## Project Structure

```
app/
  api/v1/
    deps.py         Pagination + get_mail_provider/get_mail_service/get_reply_sync_service/get_sequence_scheduler
    campaigns.py    Campaign CRUD endpoints
    investors.py    Investor CRUD endpoints
    leads.py        Lead CRUD endpoints
    drafts.py       Draft CRUD + send endpoint
    messages.py     Message read endpoints (all directions)
    mail.py         POST /mail/sync-replies — trigger inbox sync
    replies.py      GET /replies, GET /replies/{id} — inbound-only view
    sequences.py    Sequence template CRUD + step management + run-due
    region_playbooks.py  Region playbook CRUD + by-key lookup + preview-draft
    sequence_steps.py  Step PATCH + DELETE
    lead_sequences.py  Enrollment + pause/resume/stop
    router.py       Main v1 router (includes all above)
  core/             Config, logging
  db/
    base.py         SQLAlchemy DeclarativeBase
    session.py      Engine + SessionLocal + get_db()
  models/           ORM models (Campaign, Investor, Lead, Draft, Message, EventLog,
                              SequenceTemplate, SequenceStep, LeadSequenceState)
  schemas/
    common.py       Page[T] generic response
    campaign.py     CampaignCreate / Read / Update
    investor.py     InvestorCreate / Read / Update
    lead.py         LeadCreate / Read / Update + nested refs
    draft.py        DraftCreate / Read / Update
    message.py      MessageRead (all directions) + SendResponse
    reply.py        ReplySyncResponse / ReplyRead / ReplyDetailRead / NextActionSuggestion
    sequence.py     Sequence/Step/Enrollment schemas + RunDueResponse
  services/
    mail_service.py         MailService orchestrator (validate → send → persist)
    reply_sync_service.py   ReplySyncService (fetch → dedup → match → persist → classify)
    reply_classifier.py     Rule-based ReplyClassifier + NextActionSuggestion mapping
    sequence_scheduler.py   SequenceScheduler (run_due + advance_after_send)
    draft_generator.py      DraftGenerator (template-based region-aware draft assembly)
    region_scoring.py       RegionScoringHelper (per-region scoring context and fit_reason enrichment)
    lead_scoring_service.py LeadScoringService (score_lead + score_batch with EventLog entries)
    mail_providers/
      base.py               MailProvider protocol + SendResult + InboundMessage + ProviderError
      microsoft_graph.py    GraphMailProvider (send + inbox fetch via Graph API)
  main.py           FastAPI app entrypoint
migrations/         Alembic migration scripts
  versions/
    9b24de3b708e_initial_schema.py
    2aba6292d31e_add_reply_fields_to_messages.py
    4c836846f387_add_sequence_tables_and_draft_sequence_state_id.py
tests/
  conftest.py       In-memory test DB + TestClient setup
  test_api_campaigns.py
  test_api_investors.py
  test_api_leads.py
  test_api_drafts.py    Draft CRUD + send + message tests (mocked provider)
  test_api_replies.py   Reply sync + classification + reply read tests (mocked provider)
  test_db.py            ORM smoke tests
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
