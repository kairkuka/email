# Investor Outreach Web

Next.js admin frontend for the Investor Outreach CRM.

## Quick Start

```bash
# From repo root
make dev-web

# Or manually
cd apps/web
cp .env.example .env.local
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Pages

| Route | Description |
|-------|-------------|
| `/` | Dashboard — summary counts for campaigns, leads, drafts, replies, sequences |
| `/campaigns` | Campaign list + create form |
| `/leads` | Leads table with status filter; per-row actions: Score, Preview Draft, Generate Draft |
| `/leads/[id]` | Lead detail — investor info, next action suggestion |
| `/discovery` | Discovery searches list + create; run search |
| `/discovery/[searchId]` | Results review — shortlist / reject / promote to lead |
| `/drafts` | Drafts review — filter by approval status; send pending drafts |
| `/replies` | Replies inbox — expand body; filter by classification |
| `/sequences` | Sequence templates + enrollments (tabbed) |

## Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Start dev server |
| `npm run build` | Production build |
| `npm run lint` | ESLint |
| `npm run typecheck` | TypeScript type-check |
| `npm run test` | Run vitest test suite |
| `npm run test:watch` | Watch mode |

## Tests

Tests live in `__tests__/` and use [vitest](https://vitest.dev/) + [@testing-library/react](https://testing-library.com/). All API calls are mocked — no live backend needed.

```bash
npm run test
```

## Environment

Copy `.env.example` to `.env.local` and set:

- `NEXT_PUBLIC_API_BASE_URL` — backend URL (default: `http://localhost:8000`)
