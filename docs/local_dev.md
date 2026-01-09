# Local Development

## Prereqs
- Docker Desktop (or Docker Engine) + Docker Compose v2
- Python 3.11+
- Node.js 18+ (Node 20/22 recommended)
- (Optional) Ollama for local LLM: `ollama.com` (recommended for default dev)

## 1) Start infrastructure
From repo root:

```bash
docker compose up -d
```

This starts:
- Postgres (pgvector enabled) on `localhost:5432`
- Redis on `localhost:6379`

## 2) Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
```

Set `ENCRYPTION_KEY` in `backend/.env`:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Run migrations:
```bash
alembic upgrade head
```

Start API:
```bash
uvicorn shopassist.api.app:app --reload --port 8000
```

Start worker:
```bash
celery -A shopassist.workers.celery_app worker -l info
```

## 3) Frontend (admin)
```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```
Open `http://localhost:3000`.

## 4) Widget
```bash
cd widget
npm install
npm run build
```

In a real store you host `widget/dist/widget.js` on a CDN.
For local testing, you can load the widget script from the built file or run `npm run dev`.

