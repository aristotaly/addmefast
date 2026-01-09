#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "Starting Postgres+Redis (docker compose)..."
docker compose up -d

echo "Setting up backend venv..."
if [ ! -d "${ROOT_DIR}/backend/.venv" ]; then
  python3 -m venv "${ROOT_DIR}/backend/.venv"
fi

source "${ROOT_DIR}/backend/.venv/bin/activate"
python -m pip install --upgrade pip
pip install -r "${ROOT_DIR}/backend/requirements-dev.txt"

echo "Backend env (.env) setup..."
if [ ! -f "${ROOT_DIR}/backend/.env" ]; then
  cp "${ROOT_DIR}/backend/.env.example" "${ROOT_DIR}/backend/.env"
  echo "Created backend/.env from example (fill ENCRYPTION_KEY)."
fi

echo "Running migrations..."
cd "${ROOT_DIR}/backend"
alembic upgrade head

echo ""
echo "Next steps (run these in separate terminals):"
echo ""
echo "Backend API:"
echo "  cd backend && source .venv/bin/activate && uvicorn shopassist.api.app:app --reload --port 8000"
echo ""
echo "Worker:"
echo "  cd backend && source .venv/bin/activate && celery -A shopassist.workers.celery_app worker -l info"
echo ""
echo "Frontend:"
echo "  cd frontend && npm install && npm run dev"
echo ""
echo "Widget (dev build):"
echo "  cd widget && npm install && npm run dev"

