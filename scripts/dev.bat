@echo off
setlocal enabledelayedexpansion

echo Starting Postgres+Redis (docker compose)...
docker compose up -d

echo.
echo Setting up backend venv...
if not exist backend\.venv (
  py -3 -m venv backend\.venv
)

call backend\.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r backend\requirements-dev.txt

echo.
echo Backend env (.env) setup...
if not exist backend\.env (
  copy backend\.env.example backend\.env >nul
  echo Created backend\.env from example (fill ENCRYPTION_KEY).
)

echo.
echo Running migrations...
cd backend
alembic upgrade head
cd ..

echo.
echo Next steps (run these in separate terminals):
echo.
echo Backend API:
echo   cd backend ^&^& call .venv\Scripts\activate.bat ^&^& uvicorn shopassist.api.app:app --reload --port 8000
echo.
echo Worker:
echo   cd backend ^&^& call .venv\Scripts\activate.bat ^&^& celery -A shopassist.workers.celery_app worker -l info
echo.
echo Frontend:
echo   cd frontend ^&^& npm install ^&^& npm run dev
echo.
echo Widget:
echo   cd widget ^&^& npm install ^&^& npm run dev

endlocal

