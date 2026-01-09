# ShopAssist Autopilot - Product Specification

## Overview
ShopAssist Autopilot is an AI support agent for Shopify (and WooCommerce) stores that automates email support, provides a web chat widget, and handles returns workflows. It features an auditable "why it answered that" trail, ensuring grounded, safe, and accurate responses.

## Core Value Proposition
- **Automated Support**: Handles FAQ, order status, and policy questions 24/7.
- **Returns Management**: Automates return eligibility checks and request creation.
- **Safety & Control**: "Human-in-the-loop" design with draft modes and strict safety gates.
- **Auditable AI**: Every response cites sources and logs tool calls.

## User Personas
1.  **Store Owner / Admin**:
    - Connects store to Shopify.
    - Manages knowledge base (policies, FAQs).
    - Configures automation rules and safety thresholds.
    - Reviews and approves drafts (if not auto-sent).
    - Monitors analytics (ticket volume, auto-send rates).
2.  **Customer**:
    - Asks questions via chat widget or email.
    - Requests order status updates.
    - Initiates returns.
3.  **Support Agent (Human)**:
    - Handles escalated tickets.
    - Reviews complex cases the AI cannot handle.

## Key Features

### 1. Multi-Channel Support
-   **Chat Widget**: Embeddable on the store site. Handles FAQs, order lookup, and returns.
-   **Email**: Ingests emails via IMAP/Webhooks, classifies intent, and drafts/sends replies.

### 2. Knowledge Management
-   **Ingestion**: Pulls products and policies from Shopify. Accepts manual FAQ markdown and admin uploads.
-   **Indexing**: Chunks and embeds content for RAG (Retrieval Augmented Generation).
-   **Versioning**: Tracks knowledge versions to ensure consistent answers.

### 3. Order & Returns
-   **Order Lookup**: Fetches real-time order status and tracking info from Shopify (requires email + order #).
-   **Returns Eligibility**: Evaluates return requests against store policies (time window, item condition, final sale).
-   **Return Processing**: Creates return requests and provides instructions.

### 4. AI Agent Orchestrator
-   **Intent Classification**: Identifies user intent (e.g., `order_status`, `returns`, `product_question`).
-   **RAG**: Retrieves relevant knowledge chunks to answer questions.
-   **Safety Gates**: Prevents auto-sending if confidence is low, risk is high (anger, legal threat), or no grounded knowledge is found.
-   **Citations**: Explains *why* an answer was given by citing policy/FAQ snippets.

### 5. Admin Dashboard
-   **Inbox**: Unified view of chat and email tickets.
-   **Configuration**: Toggle auto-send, set confidence thresholds, manage knowledge.
-   **Analytics**: Metrics on ticket volume, resolution rates, and AI performance.

## User Flows

### Flow A: Onboarding
1.  Admin creates account and store.
2.  Connects Shopify (OAuth or Access Token).
3.  System syncs products and policies.
4.  Admin adds custom FAQs.
5.  System builds search index.

### Flow B: Chat Support
1.  Customer asks question in widget.
2.  Agent classifies intent.
3.  If `order_status`: Agent asks for details, calls Shopify API, returns status.
4.  If `policy/faq`: Agent searches knowledge, generates grounded answer with citations.
5.  Conversation saved as a ticket.

### Flow C: Returns
1.  Customer requests return.
2.  Agent collects info (items, reason).
3.  Agent checks eligibility rules.
4.  If eligible: Creates return request, gives instructions.
5.  If not: Explains why based on policy.

### Flow D: Email Support
1.  System polls support email.
2.  Creates ticket from new email.
3.  Agent drafts response based on content.
4.  If safe & auto-send enabled: Sends reply.
5.  Else: Saves as draft for Admin review.

## Constraints & Requirements
-   **Groundedness**: Answers must be based on retrieved context.
-   **Privacy**: Minimal PII storage. No full payment info.
-   **Security**: Encrypted secrets. Multi-tenant isolation.
-   **Tech Stack**: Python (FastAPI), Next.js, Postgres (pgvector), Redis, Celery/Dramatiq.
