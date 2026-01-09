# ShopAssist Autopilot

AI-powered customer support automation for e-commerce stores. Handle email support, chat widget inquiries, and returns with full transparency and human oversight.

![ShopAssist Autopilot](https://img.shields.io/badge/version-0.1.0-blue)
![Python](https://img.shields.io/badge/python-3.11+-green)
![Next.js](https://img.shields.io/badge/next.js-14+-black)
![License](https://img.shields.io/badge/license-MIT-blue)

## Features

🤖 **AI-Powered Responses** - Grounded answers based on your store policies and FAQs, never hallucinations

📧 **Email Support** - Automatic email ingestion, draft generation, and human-approved sending

💬 **Chat Widget** - Embeddable widget for real-time customer support on your store

🔄 **Returns Automation** - Evaluate return eligibility and generate instructions automatically

🔍 **Full Transparency** - Every response includes citations, tool logs, and confidence scores

👤 **Human-in-the-Loop** - Draft-only mode by default, with optional auto-send for safe responses

🛡️ **Safety Guards** - Multiple safety checks prevent auto-sending risky responses

📊 **Analytics** - Track tickets, auto-send rates, escalations, and intent distribution

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- Docker and Docker Compose

### 1. Clone and Setup

```bash
git clone https://github.com/your-org/shopassist-autopilot.git
cd shopassist-autopilot
./scripts/dev.sh
```

### 2. Start Services

```bash
# Terminal 1: Backend
cd backend && source venv/bin/activate
uvicorn shopassist.main:app --reload

# Terminal 2: Frontend
cd frontend && npm run dev
```

### 3. Access

- **Admin Dashboard**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs

### 4. Demo Data

```bash
python scripts/seed_demo_data.py
```

Login with: `demo@shopassist.ai` / `demo123456`

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend                              │
│  Next.js 14 + shadcn/ui + React Query + Tailwind            │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     Backend API                              │
│  FastAPI + SQLAlchemy 2.0 + Pydantic                        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │ Knowledge   │  │ Agent       │  │ Integrations        │ │
│  │ (RAG)       │  │ Orchestrator│  │ - Shopify           │ │
│  │ - Chunker   │  │ - Intent    │  │ - Email (IMAP/SMTP) │ │
│  │ - Embedder  │  │ - RAG       │  │ - LLM (Ollama/      │ │
│  │ - Retriever │  │ - Safety    │  │       OpenAI)       │ │
│  └─────────────┘  └─────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┴───────────────┐
              ▼                               ▼
┌─────────────────────┐         ┌─────────────────────┐
│  PostgreSQL         │         │  Redis              │
│  + pgvector         │         │  (Cache + Queue)    │
└─────────────────────┘         └─────────────────────┘
```

## Project Structure

```
shopassist-autopilot/
├── backend/                 # FastAPI backend
│   ├── shopassist/
│   │   ├── api/            # REST endpoints
│   │   ├── automation/     # AI agent
│   │   ├── core/           # Config, security
│   │   ├── db/             # Models
│   │   ├── integrations/   # External services
│   │   ├── knowledge/      # RAG pipeline
│   │   └── workers/        # Celery tasks
│   └── tests/
├── frontend/               # Next.js admin UI
├── widget/                 # Chat widget (Vanilla TS)
├── shared/                 # Shared types & prompts
├── docker/                 # Docker configs
├── scripts/                # Dev scripts
└── docs/                   # Documentation
```

## Key Concepts

### Grounded Responses

Every AI response is based on:
1. **Retrieved Knowledge** - FAQs, policies, product info from your knowledge base
2. **Order Data** - Real order lookups from Shopify
3. **Store Rules** - Configurable return policies and thresholds

If the AI can't find relevant information, it says so and escalates to a human.

### Safety Policy

Auto-send is blocked when:
- Confidence is below threshold
- No high-quality knowledge matches
- Intent is complaint or legal threat
- Refund demanded without verified order
- Abusive language detected
- Legal/chargeback threats detected

### Audit Trail

Every AI response stores:
- Retrieved knowledge chunks with similarity scores
- Tool calls (order lookup, returns check)
- Intent classification with confidence
- Safety policy decision with reasons
- Full model input/output

## Configuration

### Environment Variables

```bash
# Required
DATABASE_URL=postgresql+asyncpg://...
REDIS_URL=redis://...
ENCRYPTION_KEY=<generate-with-fernet>
JWT_SECRET=<random-secret>

# LLM (choose one)
LLM_PROVIDER=ollama  # or openai_compat
OLLAMA_BASE_URL=http://localhost:11434
OPENAI_API_KEY=sk-...  # if using OpenAI

# Optional
EMBEDDING_PROVIDER=local  # or openai
RAG_TOP_K=5
RAG_MIN_SIMILARITY=0.25
AGENT_MIN_CONFIDENCE_AUTOSEND=0.80
```

### Store Settings

Each store can configure:
- `auto_send_enabled` - Enable auto-send (default: false)
- `min_confidence_autosend` - Minimum confidence for auto-send
- `refund_sensitive_mode` - Always require human review for refunds
- `always_escalate_intents` - Intents that always escalate

## API Overview

### Authentication
- `POST /api/v1/auth/register` - Register user
- `POST /api/v1/auth/login` - Login, get tokens

### Stores
- `POST /api/v1/stores` - Create store
- `GET /api/v1/stores` - List stores
- `PATCH /api/v1/stores/{id}/settings` - Update settings

### Knowledge
- `POST /api/v1/stores/{id}/knowledge/docs` - Add document
- `POST /api/v1/stores/{id}/knowledge/reindex` - Rebuild index

### Tickets
- `GET /api/v1/stores/{id}/tickets` - List tickets
- `GET /api/v1/tickets/{id}` - Get ticket with messages

### Widget
- `POST /api/v1/widget/{store_key}/session` - Create session
- `POST /api/v1/widget/{store_key}/message` - Send message

### Shopify
- `POST /api/v1/stores/{id}/shopify/connect` - Connect store
- `POST /api/v1/stores/{id}/shopify/sync` - Sync products/policies

## Testing

```bash
# Backend tests
cd backend
pytest --cov=shopassist

# Frontend lint
cd frontend
npm run lint && npm run type-check
```

## Deployment

See [docs/deployment.md](docs/deployment.md) for full deployment guide.

Quick overview:
- **Frontend**: Vercel
- **Backend**: Fly.io or Railway
- **Database**: Supabase (PostgreSQL + pgvector)
- **Redis**: Upstash

## Widget Integration

Add to your store:

```html
<script
  src="https://app.shopassist.ai/widget.js"
  data-store="YOUR_STORE_KEY"
></script>
```

## Roadmap

- [ ] WooCommerce integration
- [ ] Multi-language support
- [ ] Advanced analytics and reporting
- [ ] Custom tool/action definitions
- [ ] Webhook integrations
- [ ] Mobile app for agents

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and linting
5. Submit a pull request

## License

MIT License - see [LICENSE](LICENSE) for details.

## Support

- Documentation: [docs/](docs/)
- Issues: GitHub Issues
- Email: support@shopassist.ai
