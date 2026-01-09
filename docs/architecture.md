# ShopAssist Autopilot — Architecture (MVP)

## Goals
- **Grounded support automation** for Shopify stores: policies/FAQs/products + order-status + returns workflow.
- **Human-in-the-loop** by default, with **safe auto-send** gated by code.
- **Auditable AI**: “why it answered that” with citations + tool logs + safety decision stored per run.
- **Multi-tenant security** with encrypted secrets and minimal PII.

## High-level system diagram
### Services
- **Backend API (FastAPI)**: REST endpoints for admin, widget, agent runs, integrations.
- **Worker (Celery + Redis)**:
  - Shopify sync jobs
  - Knowledge chunk/embed/index jobs
  - IMAP polling + email parsing jobs
  - Data retention cleanup job
- **PostgreSQL + pgvector**: primary store + full-text and vector retrieval.
- **Redis**: Celery broker/backend + optional caching/rate limiting.
- **Frontend Admin (Next.js)**: store setup, ticketing, knowledge, analytics, settings, widget preview.
- **Widget (vanilla TS)**: embed script + small UI served by backend (iframe) or direct API calls with CORS.

### Core data flows
1. **Store connect & sync**
   - Admin provides Shopify domain + access token (MVP token method).
   - API stores token **encrypted** and enqueues `shopify_sync`.
   - Worker pulls products/policies and writes `KnowledgeDocuments` → enqueues `knowledge_reindex`.
2. **Knowledge ingestion**
   - Admin creates/updates FAQ/manual docs via API.
   - Worker chunks content → embeds → stores `KnowledgeChunks` with `tsvector` + `vector`.
3. **Chat**
   - Widget creates session and posts messages.
   - API creates/loads Ticket → stores customer message → triggers agent run (sync for MVP or enqueue).
   - Agent Orchestrator performs intent + tools + retrieval + generation → stores `AgentRuns` + agent message.
4. **Email**
   - IMAP poller worker fetches new messages → parses → creates ticket + message.
   - Agent drafts reply and stores it; UI allows send.

## Repo structure (monorepo)
```
/
  backend/
    shopassist/
      api/            # FastAPI routes + schemas
      core/           # settings, logging, auth, rate limiting
      db/             # SQLAlchemy models, session, migrations
      integrations/
        shopify/      # Shopify client + sync + order lookup
        email/        # IMAP poller + parsers + SMTP sender (MVP)
        llm/          # provider abstraction (ollama + openai-compatible)
      knowledge/      # chunking, embedding, retrieval (hybrid)
      tickets/        # ticket workflows
      automation/     # safety policy + thresholds
      analytics/      # queries for overview metrics
      workers/        # Celery tasks
      security/       # encryption, PII redaction, audit log
      utils/          # shared helpers
  frontend/           # Next.js admin
  widget/             # embeddable widget build output
  shared/
    prompts/          # versioned prompts loaded by backend
    types/            # shared JSON schemas (optional)
    openapi/          # exported API spec (generated)
  docker/             # docker-compose, dev containers
  scripts/            # dev + seed + tooling
  docs/               # architecture + deployment docs
```

## Backend architecture

### FastAPI modules
- `api/routers/*`: auth, stores, shopify, knowledge, tickets, widget, email, agent, returns, analytics, settings
- `core/settings.py`: env-driven configuration
- `core/auth.py`: JWT auth, password hashing
- `core/rate_limit.py`: per-IP/per-store rate limiting (Redis)
- `db/*`: SQLAlchemy models, Alembic
- `workers/*`: Celery app + task registry

### Database
Postgres is the system of record. pgvector is used for similarity search; `tsvector` for keyword search.

**Multi-tenant isolation**:
- Every store-owned row has a `store_id`.
- All API queries require `store_id` filter and are validated against the authenticated user’s store membership.

### Secrets & encryption
- Shopify access tokens, IMAP passwords, SMTP passwords are encrypted at rest using **Fernet** (`ENCRYPTION_KEY`).
- Secrets are never returned by API.

### PII handling
- Store minimal PII: customer email and optional name.
- For order cache lookups, store `customer_email_hash` (HMAC or SHA256 with secret salt) and order identifiers.
- Addresses from Shopify payloads are redacted before persistence unless explicitly needed (MVP: do not store addresses).

### Audit log
Admin actions are written to an `AuditLog` table:
- integration changes
- settings changes (auto-send toggles/thresholds)
- deletions
- manual sends

## Knowledge & RAG design

### Chunking
- Clean HTML/markdown → normalized text.
- Split by headings/paragraphs.
- Target chunk size: ~300–800 tokens; overlap 50–100 tokens.
- Store chunk metadata: title, source_type, heading path, url/product handle, etc.

### Embeddings
- Default local embeddings: `sentence-transformers` model (configurable).
- Optional OpenAI embeddings behind a provider toggle.
- Embeddings stored in `KnowledgeChunks.embedding` (pgvector).

### Retrieval (hybrid)
For each query:
1. Vector search: `cosine_distance(embedding, query_embedding)` top N.
2. Keyword search: Postgres full-text `tsvector` with `plainto_tsquery` top M.
3. Merge + dedupe (by chunk id) and rerank by weighted score.
4. Apply `min_similarity_threshold`:
   - If no chunk passes threshold → **no answer** (ask for clarification or escalate).

### Citations
Agent output must include citations referencing exact chunk ids used:
- stored in `AgentRuns.retrieved_chunks_json` and `AgentRuns.output_json.citations`
- customer-facing response hides internal ids and shows simplified references (e.g., “Refund Policy”).

## Agent Orchestrator (deterministic + auditable)

### Pipeline
1. **Intent classification** (LLM or rules-backed):
   - `order_status`, `returns`, `shipping_policy`, `refund_policy`, `product_question`,
     `discount_request`, `complaint`, `other`
2. **Tool requirements**:
   - order-specific intents require Shopify order lookup; no order claims without it.
3. **Retrieval**:
   - hybrid retrieval top-K with similarity gating.
4. **Answer generation**:
   - LLM produces strict JSON matching a Pydantic schema.
   - One repair attempt if invalid; else escalate.
5. **SafetyPolicy**:
   - computes `allow_auto_send`, reasons, recommended_action.
6. **Persistence**:
   - `AgentRuns` stores model name, intent, confidence, retrieved chunks, tools called, safety decision, output JSON.
   - ticket message is created as draft or sent depending on mode.

### “Grounded responses only” enforcement
The orchestrator will:
- refuse to answer if retrieval set is empty or below similarity threshold
- refuse to answer order-specific questions unless Shopify lookup succeeded
- ask for required identifiers (order number + email) when missing

## Safety model (auto-send)
SafetyPolicy is a pure function over:
- intent
- confidence score
- retrieval quality stats
- tool outcomes
- risk detection (refund/legal/chargeback/abuse/anger)
- store settings (thresholds + always_escalate_intents)

Outputs:
- `allow_auto_send: bool`
- `reasons: string[]`
- `recommended_action: "draft_only" | "escalate" | "ask_more_info"`

Auto-send is only possible if:
- store setting `auto_send_enabled == true`
- intent is general/policy/product and not in always-escalate list
- no risk triggers detected
- confidence ≥ `min_confidence_autosend`
- retrieval has at least one chunk above `min_similarity_threshold`
- no order-specific claims without successful order lookup

## Shopify integration (MVP)
- Token-based private app integration.
- Sync products/policies → knowledge docs.
- Order lookup by order number + email; cache in `OrdersCache` (hashed email).
- Rate limiting + retries; failures recorded in job run logs.

## Email pipeline (MVP)
- IMAP poller task:
  - fetch new messages after last UID
  - parse subject/from/body (html→text)
  - create ticket + message
  - trigger agent draft generation
- Outbound via SMTP:
  - store SMTP credentials encrypted
  - send approved draft (and optional auto-send if safe)

## Observability & diagnostics
- Structured JSON logging with request ids.
- `JobRuns` table (or similar) storing last runs and failures for:
  - shopify sync
  - knowledge reindex
  - email polling
  - retention cleanup
- Admin diagnostics page reads latest job runs and recent errors.

## Deployment architecture (target)
- Frontend: Vercel
- Backend API + Worker: Fly.io or Railway
- Postgres + pgvector: Supabase
- Redis: Upstash or platform addon

