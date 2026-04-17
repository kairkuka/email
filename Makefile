.PHONY: install dev-api dev-web test-api lint-web typecheck-web

install:
	cd apps/api && python -m venv .venv && .venv/bin/pip install -e ".[dev]" -q
	cd apps/web && npm install

dev-api:
	cd apps/api && .venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-web:
	cd apps/web && npm run dev

test-api:
	cd apps/api && .venv/bin/pytest -v

lint-web:
	cd apps/web && npm run lint

typecheck-web:
	cd apps/web && npm run typecheck
