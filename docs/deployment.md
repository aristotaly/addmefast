# Deployment (MVP)

## Frontend (Vercel)
1. Create a new Vercel project pointing at this repo.
2. Set **Root Directory** to `frontend/`.
3. Add env vars:
   - `NEXT_PUBLIC_API_BASE_URL` = your backend URL (e.g. `https://api.shopassist.example.com`)
4. Deploy.

## Backend + Worker (Fly.io or Railway)
This repo is structured so backend and worker share the same `backend/` codebase and env.

### Required env vars
- `DATABASE_URL` (Supabase Postgres + pgvector)
- `REDIS_URL` (Upstash Redis or addon)
- `ENCRYPTION_KEY` (Fernet base64 key)
- `PII_HASH_KEY` (secret)
- `JWT_SECRET` (secret)
- `CORS_ALLOW_ORIGINS` (comma-separated admin + store domains)
- `LLM_PROVIDER` = `ollama` (if running Ollama) or `openai_compat`
- `OPENAI_API_KEY` (if using `openai_compat`)

### Postgres setup (Supabase)
- Enable pgvector extension:
  - Supabase SQL editor: `create extension if not exists vector;`
- Run migrations:
  - `alembic upgrade head`

### Redis setup (Upstash)
- Create a Redis database.
- Set `REDIS_URL` to the TLS URL.

### Worker
- Start command:
  - `celery -A shopassist.workers.celery_app worker -l info`

### API
- Start command:
  - `uvicorn shopassist.api.app:app --host 0.0.0.0 --port 8000`

## Widget hosting
Build:
```bash
cd widget
npm install
npm run build
```

Host `widget/dist/widget.js` on a CDN and embed:
```html
<script src="https://cdn.yourapp.com/widget.js" data-store="STORE_KEY" data-api-base-url="https://api.yourapp.com"></script>
```

