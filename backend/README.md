# ShopAssist Autopilot - Backend

AI-powered customer support automation for e-commerce stores.

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 16+ with pgvector extension
- Redis 7+
- (Optional) Ollama for local LLM

### Development Setup

1. **Start infrastructure services:**

```bash
cd docker
docker compose up -d
```

2. **Create virtual environment:**

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**

```bash
pip install -e ".[dev]"
```

4. **Configure environment:**

```bash
cp .env.example .env
# Edit .env with your settings
```

5. **Run database migrations:**

```bash
alembic upgrade head
```

6. **Start the development server:**

```bash
uvicorn shopassist.main:app --reload
```

7. **Access the API:**

- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=shopassist --cov-report=html

# Run specific test file
pytest tests/unit/test_auth.py
```

### Code Quality

```bash
# Format code
black shopassist tests
ruff check --fix shopassist tests

# Type checking
mypy shopassist
```

## Project Structure

```
backend/
├── alembic/              # Database migrations
├── shopassist/
│   ├── api/              # FastAPI routes
│   ├── core/             # Configuration, security
│   ├── db/               # Database models, session
│   ├── integrations/     # External service adapters
│   │   ├── shopify/      # Shopify API
│   │   ├── email/        # IMAP/SMTP
│   │   └── llm/          # LLM providers
│   ├── knowledge/        # RAG pipeline
│   ├── tickets/          # Ticket management
│   ├── automation/       # AI agent
│   ├── analytics/        # Metrics
│   ├── workers/          # Celery tasks
│   └── utils/            # Utilities
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
└── pyproject.toml
```

## API Endpoints

See `/docs` when running in development mode for full API documentation.

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login
- `POST /api/v1/auth/refresh` - Refresh token
- `GET /api/v1/auth/me` - Get current user

### Stores
- `POST /api/v1/stores` - Create store
- `GET /api/v1/stores` - List stores
- `GET /api/v1/stores/{id}` - Get store
- `PATCH /api/v1/stores/{id}` - Update store

### Tickets
- `GET /api/v1/stores/{id}/tickets` - List tickets
- `POST /api/v1/stores/{id}/tickets` - Create ticket
- `GET /api/v1/tickets/{id}` - Get ticket detail
- `PATCH /api/v1/tickets/{id}` - Update ticket

### Widget
- `POST /api/v1/widget/{store_key}/session` - Create session
- `POST /api/v1/widget/{store_key}/message` - Send message

## Environment Variables

See `.env.example` for all available configuration options.
