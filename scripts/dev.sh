#!/bin/bash
# Development startup script for ShopAssist Autopilot

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "🚀 Starting ShopAssist Autopilot Development Environment"
echo "======================================================="

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Start infrastructure services
echo ""
echo "📦 Starting infrastructure services (PostgreSQL, Redis, Ollama)..."
cd "$PROJECT_ROOT/docker"
docker compose up -d

# Wait for services to be ready
echo ""
echo "⏳ Waiting for services to be ready..."
sleep 5

# Check PostgreSQL
until docker compose exec -T postgres pg_isready -U postgres > /dev/null 2>&1; do
    echo "   Waiting for PostgreSQL..."
    sleep 2
done
echo "   ✅ PostgreSQL is ready"

# Check Redis
until docker compose exec -T redis redis-cli ping > /dev/null 2>&1; do
    echo "   Waiting for Redis..."
    sleep 2
done
echo "   ✅ Redis is ready"

# Setup backend
echo ""
echo "🐍 Setting up backend..."
cd "$PROJECT_ROOT/backend"

if [ ! -d "venv" ]; then
    echo "   Creating virtual environment..."
    python3 -m venv venv
fi

echo "   Activating virtual environment..."
source venv/bin/activate

echo "   Installing dependencies..."
pip install -e ".[dev]" -q

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "   Creating .env file..."
    cp .env.example .env
    # Generate encryption key
    ENCRYPTION_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
    sed -i.bak "s/^ENCRYPTION_KEY=.*/ENCRYPTION_KEY=$ENCRYPTION_KEY/" .env
    rm -f .env.bak
fi

# Run migrations
echo "   Running database migrations..."
alembic upgrade head 2>/dev/null || echo "   (No migrations to run or first run)"

# Setup frontend
echo ""
echo "⚛️  Setting up frontend..."
cd "$PROJECT_ROOT/frontend"

if [ ! -d "node_modules" ]; then
    echo "   Installing dependencies..."
    npm install
fi

if [ ! -f ".env.local" ]; then
    echo "   Creating .env.local file..."
    cp .env.example .env.local
fi

# Setup widget
echo ""
echo "🧩 Setting up widget..."
cd "$PROJECT_ROOT/widget"

if [ ! -d "node_modules" ]; then
    echo "   Installing dependencies..."
    npm install
fi

echo ""
echo "======================================================="
echo "✅ Development environment is ready!"
echo ""
echo "To start the services, run these commands in separate terminals:"
echo ""
echo "  Backend:"
echo "    cd backend && source venv/bin/activate"
echo "    uvicorn shopassist.main:app --reload"
echo ""
echo "  Frontend:"
echo "    cd frontend && npm run dev"
echo ""
echo "  Widget:"
echo "    cd widget && npm run dev"
echo ""
echo "Access points:"
echo "  - Backend API: http://localhost:8000"
echo "  - API Docs:    http://localhost:8000/docs"
echo "  - Frontend:    http://localhost:3000"
echo ""
echo "To stop infrastructure:"
echo "  cd docker && docker compose down"
echo ""
