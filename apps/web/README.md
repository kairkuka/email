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

## Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Start dev server |
| `npm run build` | Production build |
| `npm run lint` | ESLint |
| `npm run typecheck` | TypeScript type-check |

## Environment

Copy `.env.example` to `.env.local` and set:

- `NEXT_PUBLIC_API_BASE_URL` — backend URL (default: `http://localhost:8000`)
