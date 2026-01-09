# ShopAssist Autopilot - Architecture Document

## Overview

ShopAssist Autopilot is a multi-tenant SaaS platform that provides AI-powered customer support automation for e-commerce stores. The system integrates with Shopify (and extensible to WooCommerce) to provide:

- Automated email support with human-in-the-loop approval
- Embeddable chat widget for real-time customer assistance
- Returns workflow automation
- Full audit trail with citations and tool-call logs

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              FRONTEND LAYER                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────────┐  ┌──────────────────────┐  ┌───────────────────┐ │
│  │   Admin Dashboard    │  │    Chat Widget       │  │  Widget Preview   │ │
│  │   (Next.js 14)       │  │    (Vanilla TS)      │  │  (in Admin)       │ │
│  │   - Ticket Inbox     │  │    - iframe/shadow   │  │                   │ │
│  │   - Knowledge Mgmt   │  │    - Session mgmt    │  │                   │ │
│  │   - Analytics        │  │    - Real-time chat  │  │                   │ │
│  │   - Settings         │  │                      │  │                   │ │
│  └──────────┬───────────┘  └──────────┬───────────┘  └───────────────────┘ │
└─────────────┼───────────────────────────┼───────────────────────────────────┘
              │                           │
              ▼                           ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              API GATEWAY                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                    FastAPI Application                                │  │
│  │  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────────────┐ │  │
│  │  │ Auth       │ │ Stores     │ │ Tickets    │ │ Widget Endpoints   │ │  │
│  │  │ Endpoints  │ │ Endpoints  │ │ Endpoints  │ │ (CORS enabled)     │ │  │
│  │  └────────────┘ └────────────┘ └────────────┘ └────────────────────┘ │  │
│  │  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────────────┐ │  │
│  │  │ Knowledge  │ │ Agent      │ │ Analytics  │ │ Email Endpoints    │ │  │
│  │  │ Endpoints  │ │ Endpoints  │ │ Endpoints  │ │                    │ │  │
│  │  └────────────┘ └────────────┘ └────────────┘ └────────────────────┘ │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                    │                                        │
│                    ┌───────────────┴───────────────┐                       │
│                    ▼                               ▼                       │
│           ┌────────────────┐              ┌────────────────┐               │
│           │ Rate Limiter   │              │ Request ID     │               │
│           │ (Redis)        │              │ Middleware     │               │
│           └────────────────┘              └────────────────┘               │
└─────────────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           CORE SERVICES LAYER                                │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌────────────────────────────────────────────────────────────────────────┐│
│  │                    Agent Orchestrator                                   ││
│  │  ┌───────────────┐ ┌───────────────┐ ┌───────────────┐ ┌─────────────┐ ││
│  │  │ Intent        │ │ RAG           │ │ Response      │ │ Safety      │ ││
│  │  │ Classifier    │ │ Retriever     │ │ Generator     │ │ Policy      │ ││
│  │  └───────────────┘ └───────────────┘ └───────────────┘ └─────────────┘ ││
│  │  ┌───────────────┐ ┌───────────────┐ ┌───────────────────────────────┐ ││
│  │  │ Tool          │ │ Confidence    │ │ Auto-Send Decision Engine     │ ││
│  │  │ Executor      │ │ Calculator    │ │                               │ ││
│  │  └───────────────┘ └───────────────┘ └───────────────────────────────┘ ││
│  └────────────────────────────────────────────────────────────────────────┘│
│                                                                             │
│  ┌────────────────────┐  ┌────────────────────┐  ┌────────────────────────┐│
│  │ Knowledge Service  │  │ Ticket Service     │  │ Returns Service        ││
│  │ - Chunking         │  │ - CRUD             │  │ - Eligibility check    ││
│  │ - Embedding        │  │ - State machine    │  │ - Request creation     ││
│  │ - Hybrid search    │  │ - SLA tracking     │  │ - Instructions gen     ││
│  └────────────────────┘  └────────────────────┘  └────────────────────────┘│
│                                                                             │
│  ┌────────────────────┐  ┌────────────────────┐  ┌────────────────────────┐│
│  │ Analytics Service  │  │ Automation Rules   │  │ Email Service          ││
│  │ - Metrics calc     │  │ - Threshold mgmt   │  │ - IMAP polling         ││
│  │ - Aggregations     │  │ - Keyword filters  │  │ - SMTP sending         ││
│  └────────────────────┘  └────────────────────┘  └────────────────────────┘│
└─────────────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          INTEGRATION LAYER                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌────────────────────┐  ┌────────────────────┐  ┌────────────────────────┐│
│  │ LLM Provider       │  │ Shopify Adapter    │  │ Email Adapter          ││
│  │ ┌────────────────┐ │  │ - Products sync    │  │ - IMAP client          ││
│  │ │ Ollama         │ │  │ - Policies sync    │  │ - SMTP client          ││
│  │ │ (default)      │ │  │ - Order lookup     │  │ - Webhook stub         ││
│  │ └────────────────┘ │  │ - Rate limiting    │  │                        ││
│  │ ┌────────────────┐ │  └────────────────────┘  └────────────────────────┘│
│  │ │ OpenAI-        │ │                                                    │
│  │ │ Compatible     │ │  ┌────────────────────┐  ┌────────────────────────┐│
│  │ └────────────────┘ │  │ WooCommerce Stub   │  │ Embedding Provider     ││
│  └────────────────────┘  │ (interface only)   │  │ - sentence-transformers││
│                          └────────────────────┘  │ - OpenAI optional      ││
│                                                  └────────────────────────┘│
└─────────────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          WORKER LAYER (Celery)                               │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌────────────────────┐  ┌────────────────────┐  ┌────────────────────────┐│
│  │ Sync Workers       │  │ Indexing Workers   │  │ Email Workers          ││
│  │ - shopify_sync     │  │ - chunk_document   │  │ - poll_imap            ││
│  │ - products_sync    │  │ - embed_chunks     │  │ - send_email           ││
│  │ - policies_sync    │  │ - rebuild_index    │  │ - process_inbound      ││
│  └────────────────────┘  └────────────────────┘  └────────────────────────┘│
│                                                                             │
│  ┌────────────────────┐  ┌────────────────────┐  ┌────────────────────────┐│
│  │ Agent Workers      │  │ Maintenance        │  │ Analytics Workers      ││
│  │ - run_agent        │  │ - data_retention   │  │ - compute_metrics      ││
│  │ - evaluate_return  │  │ - cleanup_old_data │  │ - aggregate_stats      ││
│  └────────────────────┘  └────────────────────┘  └────────────────────────┘│
└─────────────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          DATA LAYER                                          │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────┐  ┌──────────────────────────────┐ │
│  │         PostgreSQL + pgvector       │  │           Redis              │ │
│  │  ┌─────────────────────────────┐   │  │  ┌────────────────────────┐  │ │
│  │  │ Core Tables                 │   │  │  │ Celery Broker          │  │ │
│  │  │ - users, stores             │   │  │  └────────────────────────┘  │ │
│  │  │ - tickets, messages         │   │  │  ┌────────────────────────┐  │ │
│  │  │ - customers                 │   │  │  │ Rate Limit Counters    │  │ │
│  │  └─────────────────────────────┘   │  │  └────────────────────────┘  │ │
│  │  ┌─────────────────────────────┐   │  │  ┌────────────────────────┐  │ │
│  │  │ Knowledge Tables            │   │  │  │ Session Cache          │  │ │
│  │  │ - documents, chunks         │   │  │  └────────────────────────┘  │ │
│  │  │ - embeddings (vector)       │   │  │  ┌────────────────────────┐  │ │
│  │  └─────────────────────────────┘   │  │  │ Order Lookup Cache     │  │ │
│  │  ┌─────────────────────────────┐   │  │  └────────────────────────┘  │ │
│  │  │ Audit Tables                │   │  │                              │ │
│  │  │ - agent_runs                │   │  │                              │ │
│  │  │ - audit_logs                │   │  │                              │ │
│  │  └─────────────────────────────┘   │  │                              │ │
│  └─────────────────────────────────────┘  └──────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Module Descriptions

### 1. API Layer (`backend/shopassist/api/`)

RESTful API endpoints organized by domain:

- **auth.py**: User registration, login, JWT token management
- **stores.py**: Store CRUD, settings management
- **tickets.py**: Ticket lifecycle management
- **knowledge.py**: Knowledge document and chunk management
- **agent.py**: Agent run triggers and draft management
- **widget.py**: Public widget endpoints (CORS enabled)
- **analytics.py**: Dashboard metrics and aggregations
- **shopify.py**: Shopify connection and sync endpoints
- **email.py**: Email account configuration endpoints

### 2. Core Layer (`backend/shopassist/core/`)

Business logic and domain services:

- **config.py**: Application configuration (Pydantic Settings)
- **security.py**: Password hashing, JWT encoding/decoding
- **encryption.py**: Fernet encryption for secrets
- **exceptions.py**: Custom exception hierarchy
- **middleware.py**: Request ID, logging, error handling

### 3. Database Layer (`backend/shopassist/db/`)

SQLAlchemy models and database utilities:

- **models.py**: All SQLAlchemy ORM models
- **session.py**: Database session management
- **migrations/**: Alembic migration files

### 4. Integrations (`backend/shopassist/integrations/`)

External service adapters:

#### Shopify (`integrations/shopify/`)
- **client.py**: Shopify Admin API client
- **sync.py**: Product and policy synchronization
- **orders.py**: Order lookup and caching

#### Email (`integrations/email/`)
- **imap_client.py**: IMAP polling implementation
- **smtp_client.py**: SMTP sending implementation
- **parser.py**: Email body parsing and extraction
- **webhook_stub.py**: Mailgun/SendGrid webhook interface

#### LLM (`integrations/llm/`)
- **base.py**: Abstract LLM provider interface
- **ollama.py**: Ollama adapter (default)
- **openai_compat.py**: OpenAI-compatible API adapter
- **embeddings.py**: Embedding provider abstraction

### 5. Knowledge System (`backend/shopassist/knowledge/`)

RAG pipeline components:

- **chunker.py**: Text chunking with overlap
- **embedder.py**: Embedding generation
- **indexer.py**: Vector index management
- **retriever.py**: Hybrid search (BM25 + vector)
- **reranker.py**: Result ranking and deduplication

### 6. Tickets (`backend/shopassist/tickets/`)

Ticket management:

- **service.py**: Ticket CRUD and state machine
- **assignment.py**: Agent assignment logic
- **sla.py**: SLA tracking and alerts

### 7. Automation (`backend/shopassist/automation/`)

AI agent orchestration:

- **orchestrator.py**: Main agent workflow
- **intent_classifier.py**: Intent detection
- **rag_answerer.py**: RAG-based response generation
- **safety_policy.py**: Auto-send safety gates
- **tool_executor.py**: Tool call execution (order lookup, returns)
- **returns_evaluator.py**: Returns eligibility logic

### 8. Analytics (`backend/shopassist/analytics/`)

Metrics and reporting:

- **metrics.py**: Metric calculation
- **aggregator.py**: Time-series aggregations
- **queries.py**: Optimized analytics queries

### 9. Workers (`backend/shopassist/workers/`)

Celery task definitions:

- **celery_app.py**: Celery application configuration
- **sync_tasks.py**: Shopify sync tasks
- **indexing_tasks.py**: Knowledge indexing tasks
- **email_tasks.py**: Email polling and sending tasks
- **agent_tasks.py**: Background agent execution
- **maintenance_tasks.py**: Data retention, cleanup

### 10. Security (`backend/shopassist/security/`)

Security utilities:

- **rate_limiter.py**: Redis-based rate limiting
- **input_sanitizer.py**: HTML/XSS prevention
- **audit_logger.py**: Admin action logging
- **pii_redactor.py**: PII redaction utilities

## Data Flow Diagrams

### Chat Widget Flow

```
Customer → Widget → POST /widget/{store_key}/message
                           │
                           ▼
                    ┌──────────────┐
                    │ Create/Get   │
                    │ Session      │
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │ Get/Create   │
                    │ Ticket       │
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │ Agent        │
                    │ Orchestrator │
                    └──────┬───────┘
                           │
         ┌─────────────────┼─────────────────┐
         ▼                 ▼                 ▼
   ┌───────────┐    ┌───────────┐    ┌───────────┐
   │ Intent    │    │ RAG       │    │ Tool      │
   │ Classify  │    │ Retrieve  │    │ Execute   │
   └─────┬─────┘    └─────┬─────┘    └─────┬─────┘
         │                │                │
         └────────────────┼────────────────┘
                          ▼
                   ┌──────────────┐
                   │ Generate     │
                   │ Response     │
                   └──────┬───────┘
                          │
                          ▼
                   ┌──────────────┐
                   │ Safety       │
                   │ Policy Check │
                   └──────┬───────┘
                          │
                          ▼
                   ┌──────────────┐
                   │ Store        │
                   │ AgentRun     │
                   └──────┬───────┘
                          │
                          ▼
                   Return response with citations
```

### Email Pipeline Flow

```
                    ┌──────────────┐
                    │ IMAP Inbox   │
                    └──────┬───────┘
                           │
              poll_imap_task (every N seconds)
                           │
                           ▼
                    ┌──────────────┐
                    │ Fetch New    │
                    │ Emails       │
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │ Parse Email  │
                    │ Extract Body │
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │ Create/Match │
                    │ Customer     │
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │ Create       │
                    │ Ticket       │
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │ Agent        │
                    │ Orchestrator │
                    └──────┬───────┘
                           │
                           ▼
               ┌───────────┴───────────┐
               ▼                       ▼
        ┌─────────────┐         ┌─────────────┐
        │ Draft Only  │         │ Auto-Send   │
        │ (default)   │         │ (if safe)   │
        └──────┬──────┘         └──────┬──────┘
               │                       │
               ▼                       ▼
        Admin reviews          SMTP send + update
        and sends              OutboundEmail status
```

## Security Model

### Authentication & Authorization

1. **JWT-based authentication** with short-lived access tokens (15 min) and refresh tokens (7 days)
2. **Role-based access control**: owner, admin, agent
3. **Store-level isolation**: All queries filtered by store_id
4. **Widget authentication**: Store-specific API keys (store_key)

### Data Protection

1. **Encryption at rest**:
   - Shopify access tokens: Fernet encryption
   - IMAP/SMTP passwords: Fernet encryption
   - Encryption key stored in environment variable

2. **PII handling**:
   - Customer emails hashed for order cache lookups
   - Addresses redacted by default in displays
   - Minimal PII stored: email, name, order_id

3. **Data retention**:
   - Configurable retention period per store
   - Automatic cleanup of old conversations
   - Audit logs retained separately

### Input Validation

1. **API validation**: Pydantic models for all inputs
2. **SQL injection prevention**: SQLAlchemy ORM with parameterized queries
3. **XSS prevention**: HTML sanitization on all user inputs
4. **Rate limiting**: Redis-based per-IP and per-store limits

### Audit Trail

Every AI response stores:
- Retrieved knowledge chunks (IDs and snippets)
- Tool calls made (order lookup, returns check)
- Model input/output metadata (no secrets)
- Safety policy decision with reasons
- Confidence scores

## RAG Approach

### Chunking Strategy

1. **Chunk size**: 300-800 tokens
2. **Overlap**: 50-100 tokens
3. **Splitting logic**:
   - Split by headings (h1, h2, h3)
   - Then by paragraphs
   - Then by sentences if still too long

### Embedding

1. **Default**: sentence-transformers (all-MiniLM-L6-v2)
2. **Optional**: OpenAI embeddings (text-embedding-3-small)
3. **Vector dimensions**: 384 (sentence-transformers) or 1536 (OpenAI)

### Hybrid Search

1. **BM25 (keyword)**: PostgreSQL tsvector/tsquery
2. **Vector similarity**: pgvector cosine distance
3. **Fusion**: Reciprocal Rank Fusion (RRF)
4. **Top-K**: 5 chunks default, configurable

### Quality Gates

1. **Minimum similarity threshold**: 0.25 (configurable)
2. **If no chunks pass threshold**: Do not answer, escalate
3. **Confidence calculation**: Based on top chunk scores and intent clarity

## Auto-Send Safety Model

### Safety Policy Checks

```python
class SafetyPolicy:
    def evaluate(self, context: SafetyContext) -> SafetyDecision:
        reasons = []
        
        # Check 1: Intent safety
        if context.intent in NEVER_AUTO_SEND_INTENTS:
            reasons.append(f"Intent '{context.intent}' requires human review")
        
        # Check 2: Confidence threshold
        if context.confidence < context.store_settings.min_confidence:
            reasons.append(f"Confidence {context.confidence} below threshold")
        
        # Check 3: Knowledge retrieval quality
        if context.max_chunk_similarity < context.store_settings.min_similarity:
            reasons.append("No high-quality knowledge matches found")
        
        # Check 4: Refund/legal detection
        if context.has_refund_demand and not context.order_verified:
            reasons.append("Refund demanded without verified order")
        
        # Check 5: Threat detection
        if context.has_legal_threat or context.has_chargeback_mention:
            reasons.append("Legal/chargeback threat detected")
        
        # Check 6: Abusive language
        if context.has_abusive_language:
            reasons.append("Abusive language detected")
        
        allow_auto_send = len(reasons) == 0 and context.store_settings.auto_send_enabled
        
        return SafetyDecision(
            allow_auto_send=allow_auto_send,
            reasons=reasons,
            recommended_action=self._get_recommendation(reasons)
        )
```

### Never Auto-Send Intents

- `complaint`
- `legal_threat`
- `chargeback`
- `custom_exception_request`

### Always Require Human Review

- Refund decisions (configurable)
- Order-specific claims without verified order
- Low confidence responses
- No matching knowledge

## Deployment Architecture

### Production Setup

```
┌─────────────────────────────────────────────────────────────────┐
│                         Cloudflare                              │
│                        (CDN + WAF)                              │
└───────────────────────────┬─────────────────────────────────────┘
                            │
          ┌─────────────────┴─────────────────┐
          ▼                                   ▼
┌─────────────────────┐             ┌─────────────────────┐
│      Vercel         │             │    Fly.io/Railway   │
│  (Frontend Admin)   │             │     (Backend)       │
│  - Next.js SSR      │             │  - FastAPI          │
│  - Edge functions   │             │  - Celery workers   │
│  - Widget hosting   │             │  - Auto-scaling     │
└─────────────────────┘             └──────────┬──────────┘
                                               │
                    ┌──────────────────────────┼──────────────────┐
                    ▼                          ▼                  ▼
          ┌─────────────────┐        ┌─────────────────┐  ┌──────────────┐
          │    Supabase     │        │     Upstash     │  │   Ollama     │
          │   PostgreSQL    │        │      Redis      │  │  (or OpenAI) │
          │   + pgvector    │        │    (Serverless) │  │              │
          └─────────────────┘        └─────────────────┘  └──────────────┘
```

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql://...

# Redis
REDIS_URL=redis://...

# Security
ENCRYPTION_KEY=<32-byte-base64>
JWT_SECRET=<random-secret>

# LLM
LLM_PROVIDER=ollama|openai_compat
OLLAMA_BASE_URL=http://localhost:11434
OPENAI_API_KEY=<optional>
OPENAI_BASE_URL=<optional-for-compat>

# Embeddings
EMBEDDING_PROVIDER=local|openai
EMBEDDING_MODEL=all-MiniLM-L6-v2

# Email
SMTP_HOST=<optional>
SMTP_PORT=587
SMTP_USER=<optional>
SMTP_PASSWORD=<optional>
```

## Performance Considerations

1. **Connection pooling**: SQLAlchemy async pool for database
2. **Redis caching**: Order lookups cached for 15 minutes
3. **Batch embeddings**: Process multiple chunks in single embedding call
4. **Background processing**: Heavy operations offloaded to Celery
5. **Rate limiting**: Protect Shopify API quota

## Monitoring & Observability

1. **Structured logging**: JSON format with request IDs
2. **Error tracking**: Stored in database with stack traces
3. **Job monitoring**: Celery task status and history
4. **Metrics**: Request latency, error rates, queue depths
