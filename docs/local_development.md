# ShopAssist Autopilot - Local Development Guide

This guide covers setting up ShopAssist Autopilot for local development.

## Prerequisites

- Python 3.11+
- Node.js 20+
- Docker and Docker Compose
- Git

## Quick Start

### 1. Clone and Setup

```bash
# Clone the repository
git clone https://github.com/your-org/shopassist-autopilot.git
cd shopassist-autopilot

# Run the development setup script
./scripts/dev.sh
```

The script will:
- Start PostgreSQL, Redis, and Ollama via Docker
- Create Python virtual environment
- Install all dependencies
- Create environment files

### 2. Start Services

Open three terminal windows:

**Terminal 1: Backend**
```bash
cd backend
source venv/bin/activate
uvicorn shopassist.main:app --reload
```

**Terminal 2: Frontend**
```bash
cd frontend
npm run dev
```

**Terminal 3: Celery Worker (optional)**
```bash
cd backend
source venv/bin/activate
celery -A shopassist.workers.celery_app worker -l info
```

### 3. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## Manual Setup

If you prefer to set things up manually:

### Backend

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# Copy environment file
cp .env.example .env

# Generate encryption key
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# Add the key to .env

# Start infrastructure
cd ../docker
docker compose up -d

# Run migrations
cd ../backend
alembic upgrade head

# Start server
uvicorn shopassist.main:app --reload
```

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Copy environment file
cp .env.example .env.local

# Start development server
npm run dev
```

### Widget

```bash
cd widget

# Install dependencies
npm install

# Start development server
npm run dev
```

## Seed Demo Data

To populate the database with sample data:

```bash
cd backend
source venv/bin/activate
python ../scripts/seed_demo_data.py
```

This creates:
- Demo user: `demo@shopassist.ai` / `demo123456`
- Demo store with sample tickets and knowledge

## Running Tests

### Backend Tests

```bash
cd backend
source venv/bin/activate

# Run all tests
pytest

# Run with coverage
pytest --cov=shopassist --cov-report=html

# Run specific test file
pytest tests/unit/test_security.py

# Run specific test
pytest tests/unit/test_security.py::TestPasswordHashing::test_hash_password
```

### Frontend Tests

```bash
cd frontend

# Run linting
npm run lint

# Run type checking
npm run type-check
```

## Code Quality

### Backend

```bash
cd backend
source venv/bin/activate

# Format code
black shopassist tests

# Lint
ruff check shopassist tests

# Fix lint issues
ruff check --fix shopassist tests

# Type check
mypy shopassist
```

### Frontend

```bash
cd frontend

# Lint
npm run lint
```

## LLM Configuration

### Using Ollama (Default)

1. Ollama is included in docker-compose
2. Pull a model:
   ```bash
   docker exec -it shopassist-ollama ollama pull llama3.2
   ```

3. Configure in `.env`:
   ```
   LLM_PROVIDER=ollama
   OLLAMA_BASE_URL=http://localhost:11434
   OLLAMA_MODEL=llama3.2
   ```

### Using OpenAI

1. Get an API key from https://platform.openai.com

2. Configure in `.env`:
   ```
   LLM_PROVIDER=openai_compat
   OPENAI_API_KEY=sk-your-key-here
   OPENAI_MODEL=gpt-4o-mini
   ```

## Database Management

### Create Migration

```bash
cd backend
source venv/bin/activate
alembic revision --autogenerate -m "description of changes"
```

### Apply Migrations

```bash
alembic upgrade head
```

### Rollback Migration

```bash
alembic downgrade -1
```

### Reset Database

```bash
# Stop services
cd docker
docker compose down

# Remove volume
docker volume rm docker_postgres_data

# Start fresh
docker compose up -d

# Run migrations
cd ../backend
alembic upgrade head
```

## Common Issues

### Port already in use

```bash
# Find process using port 8000
lsof -i :8000

# Kill the process
kill -9 <PID>
```

### Database connection failed

1. Check Docker is running: `docker ps`
2. Check PostgreSQL logs: `docker logs shopassist-postgres`
3. Verify connection string in `.env`

### Ollama model not found

```bash
docker exec -it shopassist-ollama ollama list
docker exec -it shopassist-ollama ollama pull llama3.2
```

### Import errors

Make sure you're in the virtual environment:
```bash
source venv/bin/activate
which python  # Should show venv path
```

## Project Structure

```
shopassist-autopilot/
├── backend/
│   ├── shopassist/          # Main application
│   │   ├── api/             # API routes
│   │   ├── automation/      # AI agent
│   │   ├── core/            # Config, security
│   │   ├── db/              # Models, migrations
│   │   ├── integrations/    # External services
│   │   ├── knowledge/       # RAG pipeline
│   │   └── workers/         # Celery tasks
│   ├── tests/               # Test suite
│   └── alembic/             # DB migrations
├── frontend/                # Next.js admin UI
├── widget/                  # Chat widget
├── shared/                  # Shared types, prompts
├── docker/                  # Docker configs
├── scripts/                 # Dev scripts
└── docs/                    # Documentation
```

## Useful Commands

```bash
# Watch backend logs
cd docker && docker compose logs -f

# Access PostgreSQL
docker exec -it shopassist-postgres psql -U postgres -d shopassist

# Access Redis CLI
docker exec -it shopassist-redis redis-cli

# Check Celery tasks
celery -A shopassist.workers.celery_app inspect active
```
