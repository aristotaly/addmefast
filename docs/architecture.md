# ShopAssist Autopilot - Architecture

## High-Level Overview

ShopAssist is a multi-tenant SaaS application designed with a microservices-like modular monolith architecture. It consists of a backend API, background workers, a frontend admin dashboard, and an embeddable chat widget.

### System Components

1.  **Backend API (FastAPI)**:
    -   Handles REST API requests from Frontend and Widget.
    -   Manages business logic, database interactions, and orchestrates the AI agent.
    -   Integrates with external services (Shopify, LLM Providers, Email).

2.  **Background Workers (Celery/Dramatiq)**:
    -   Async tasks for long-running operations.
    -   **Tasks**:
        -   `sync_store_data`: Pulls products/policies from Shopify.
        -   `process_email_inbox`: Polls IMAP for new emails.
        -   `generate_embeddings`: Chunks text and generates vectors.
        -   `run_agent_pipeline`: Executes the AI logic for a ticket.

3.  **Database (PostgreSQL + pgvector)**:
    -   Stores relational data (Users, Stores, Tickets, Orders).
    -   Stores vector embeddings for Knowledge chunks (using `pgvector`).

4.  **Cache & Broker (Redis)**:
    -   Message broker for background workers.
    -   Caching for frequent data (e.g., simple order lookups, session state).

5.  **Frontend Admin (Next.js)**:
    -   React-based dashboard for Store Owners.
    -   Uses `shadcn/ui` and `React Query`.

6.  **Chat Widget (Vanilla TS)**:
    -   Lightweight script embeddable on client stores.
    -   Communicates with Backend API via secure public endpoints.

## Data Flow

### 1. Ingestion (Knowledge)
`Shopify API` -> `Worker (Sync)` -> `Raw Text` -> `Chunker` -> `Embedding Model` -> `Postgres (Vectors)`

### 2. Request Handling (Chat/Email)
`User Input` -> `API` -> `Agent Orchestrator`:
    1.  **Intent Classification** (LLM)
    2.  **Tool Execution** (e.g., Shopify Order Lookup)
    3.  **Retrieval** (Vector Search + Keyword Search)
    4.  **Response Generation** (LLM + Context)
    5.  **Safety Check** (Guardrails)
    6.  **Output** (Draft or Message)

## Module Design

### Backend (`/backend/shopassist/`)
-   `api/`: FastAPI routers and dependency injection.
-   `core/`: Config, logging, exceptions.
-   `db/`: SQLAlchemy models and session management.
-   `integrations/`: Adapters for external services.
    -   `shopify/`: Client for Shopify REST/GraphQL APIs.
    -   `email/`: IMAP/SMTP handlers.
    -   `llm/`: Interface for OpenAI/Ollama.
-   `knowledge/`: Logic for document management, chunking, and search.
-   `tickets/`: Ticket CRUD and workflow logic.
-   `automation/`: Rules engine for auto-send and escalation.
-   `workers/`: Task definitions for background jobs.

### Frontend (`/frontend/`)
-   Next.js App Router structure.
-   `app/`: Pages and layouts.
-   `components/`: Reusable UI components.
-   `lib/`: API clients, hooks, utils.

### Shared (`/shared/`)
-   `types/`: TypeScript interfaces shared between FE/Widget/BE (generated or synced).
-   `prompts/`: Text files containing LLM system prompts.

## Security Model

-   **Authentication**: JWT for Admin Users. API Keys/Store Keys for Widget.
-   **Encryption**:
    -   Shopify Access Tokens and Email Passwords encrypted at rest (Fernet).
-   **Isolation**:
    -   All DB queries scoped by `store_id`.
    -   Knowledge retrieval strictly filtered by `store_id`.
-   **PII**:
    -   Customer emails hashed for cache keys where possible.
    -   Minimal data retention policies.

## RAG Strategy
-   **Hybrid Search**: Combine dense vector similarity (semantic) with sparse keyword search (BM25/Postgres `tsvector`).
-   **Re-ranking**: (Optional for MVP) Re-rank top results for better precision.
-   **Strict Citation**: The LLM is prompted to strictly use provided context and cite chunk IDs.

## Deployment
-   **Backend**: Dockerized, deployable to Fly.io/Railway.
-   **Frontend**: Vercel.
-   **DB**: Managed Supabase or self-hosted Postgres.
