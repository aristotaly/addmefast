@echo off
REM Development startup script for ShopAssist Autopilot (Windows)

echo 🚀 Starting ShopAssist Autopilot Development Environment
echo =======================================================

REM Check if Docker is running
docker info >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo ❌ Docker is not running. Please start Docker first.
    exit /b 1
)

REM Start infrastructure services
echo.
echo 📦 Starting infrastructure services (PostgreSQL, Redis, Ollama)...
cd /d "%~dp0..\docker"
docker compose up -d

REM Wait for services
echo.
echo ⏳ Waiting for services to be ready...
timeout /t 5 /nobreak >nul

REM Setup backend
echo.
echo 🐍 Setting up backend...
cd /d "%~dp0..\backend"

if not exist "venv" (
    echo    Creating virtual environment...
    python -m venv venv
)

echo    Activating virtual environment...
call venv\Scripts\activate.bat

echo    Installing dependencies...
pip install -e ".[dev]" -q

REM Create .env if it doesn't exist
if not exist ".env" (
    echo    Creating .env file...
    copy .env.example .env
    REM Note: Manual encryption key generation needed on Windows
    echo    ⚠️  Please generate an encryption key manually
)

REM Setup frontend
echo.
echo ⚛️  Setting up frontend...
cd /d "%~dp0..\frontend"

if not exist "node_modules" (
    echo    Installing dependencies...
    npm install
)

if not exist ".env.local" (
    echo    Creating .env.local file...
    copy .env.example .env.local
)

REM Setup widget
echo.
echo 🧩 Setting up widget...
cd /d "%~dp0..\widget"

if not exist "node_modules" (
    echo    Installing dependencies...
    npm install
)

echo.
echo =======================================================
echo ✅ Development environment is ready!
echo.
echo To start the services, run these commands in separate terminals:
echo.
echo   Backend:
echo     cd backend ^&^& venv\Scripts\activate
echo     uvicorn shopassist.main:app --reload
echo.
echo   Frontend:
echo     cd frontend ^&^& npm run dev
echo.
echo   Widget:
echo     cd widget ^&^& npm run dev
echo.
echo Access points:
echo   - Backend API: http://localhost:8000
echo   - API Docs:    http://localhost:8000/docs
echo   - Frontend:    http://localhost:3000
echo.
echo To stop infrastructure:
echo   cd docker ^&^& docker compose down
echo.
