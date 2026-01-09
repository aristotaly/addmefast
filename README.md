# ShopAssist Autopilot (Idea #5) — Monorepo

ShopAssist Autopilot is an end-to-end SaaS MVP that provides:
- **Admin portal** (Next.js): stores, tickets inbox, knowledge manager, settings, analytics
- **Backend API** (FastAPI): multi-tenant store management, ticketing, knowledge + RAG, Shopify + email pipelines
- **Widget** (vanilla TS): embeddable chat widget via a single script tag
- **Worker** (Celery + Redis): Shopify sync, knowledge indexing, IMAP polling, retention cleanup
- **Postgres + pgvector**: hybrid retrieval (full-text + vector)

## Repo layout
```
/backend   FastAPI API + Celery worker
/frontend  Next.js admin portal
/widget    embeddable widget build (widget.js)
/shared    prompts + shared types/openapi
/docs      product spec + architecture + deployment docs
/scripts   dev scripts + seed/demo tooling
```

## Local dev (high level)
- Start infra: `docker compose up -d`
- Backend: install deps + run migrations + start API
- Frontend: `npm install && npm run dev`
- Widget: `npm install && npm run build` (served via CDN in prod; via local file in dev)

See:
- `docs/product_spec.md`
- `docs/architecture.md`
- `scripts/dev.sh` (macOS/Linux) or `scripts/dev.bat` (Windows)

## Note about legacy files
This repository originally contained unrelated legacy browser-extension files at the repo root.
They are not used by ShopAssist Autopilot; the SaaS code lives under the monorepo folders above.
