# ShopAssist Autopilot — Product Spec (MVP)

## Summary
**ShopAssist Autopilot** is a multi-tenant SaaS that helps Shopify stores automate customer support via **email** and an embedded **web chat widget**, grounded strictly in the store’s knowledge (policies/FAQs/products) and verified order data from Shopify. It provides an admin portal for reviewing tickets, approving drafts, managing knowledge, configuring automation thresholds, and viewing analytics. Every agent response is **auditable** (“why it answered that”) with **citations**, **tool-call logs**, and **safety/risk flags**.

## Target users
- **Store owners / support managers**: configure integrations, knowledge, automation rules; manage tickets; approve drafts; monitor analytics.
- **Customers**: ask questions in chat or email; get grounded answers and guided returns/order status help.

## Non-negotiable constraints (MVP)
1. **Grounded responses only**: answers must be based on retrieved store knowledge and/or Shopify order data. If not found, the agent must ask for more info or escalate.
2. **Safe auto-send**: allowed only for FAQ/policy/general intents with confidence ≥ threshold and with no refund/legal/chargeback/abuse/sensitive content. No order-specific claims unless order lookup succeeded.
3. **Human-in-the-loop**: default **draft-only**; store can enable auto-send with safety gates.
4. **Privacy**: do not store payment details; store minimal PII (email, name optional, order id). Addresses are redacted by default.
5. **Multi-tenant isolation**: each store is isolated at DB row level; secrets are encrypted and never returned via API.
6. **Auditing**: persist retrieval set, tools called, model I/O metadata, safety decision, and output JSON per agent run (no secrets).

## MVP user flows

### Flow A — Connect store (admin)
1. User registers/logs in.
2. User creates a Store.
3. Store connects Shopify via **private app token** (MVP); OAuth is optional later.
4. System syncs:
   - Shop info
   - Products (title/description/variants/tags/urls)
   - Policies (refund/shipping/terms/privacy where accessible)
5. Admin adds FAQs/knowledge (markdown) and optional return rules overrides.
6. System chunks + embeds knowledge and builds index (pgvector + tsvector).

### Flow B — Customer chat (widget)
1. Customer opens widget on store site.
2. Customer asks “Where is my order?”
3. Agent asks for order number + email if missing.
4. Agent uses Shopify order lookup tool:
   - If match: return fulfillment + tracking info.
   - If no match: ask clarifying question or escalate.
5. Response includes friendly text + next steps; internally stores citations and tool logs.
6. Conversation persists as a Ticket (messages + agent runs).

### Flow C — Returns handling
1. Customer requests a return.
2. Agent collects order/email, item(s), reason, condition.
3. Agent evaluates eligibility using store rules (policy + overrides):
   - time window
   - final sale / excluded items
   - opened/used restrictions
4. Agent responds:
   - If eligible: create `ReturnRequest` and provide instructions.
   - If not eligible: explain with citations + offer escalation.
5. Ticket updated and visible in admin.

### Flow D — Email support pipeline
1. Admin configures IMAP inbox.
2. Poller job fetches new emails, creates/updates ticket, runs agent draft.
3. Admin reviews draft with citations/tools/safety notes and clicks Send.
4. If auto-send enabled and safe policy passes, system can auto-send.

## Core product capabilities (MVP)

### Knowledge ingestion & RAG
- Sources: Shopify products, Shopify policies, admin FAQ/manual markdown.
- Chunking: heading/paragraph-aware chunks ~300–800 tokens with overlap.
- Index: hybrid retrieval
  - keyword search via Postgres `tsvector`
  - vector similarity via pgvector embeddings
  - merge + dedupe + top-K
- “No answer” rule: if retrieval is weak (no chunk above similarity threshold), agent must not answer.
- Versioning: knowledge version per store; reindex on updates.

### Ticketing
- Channels: chat + email.
- States: open, pending_customer, pending_agent, resolved, escalated.
- Risk flags: angry/high-risk, refund-requested.
- Assignment: unassigned or assigned to a user.

### Agent orchestration (auditable)
Strict pipeline:
1. Intent classification.
2. If order-specific → require Shopify order lookup tool.
3. Retrieve top-K knowledge chunks.
4. LLM generates strict JSON output with citations (chunk ids).
5. Validate JSON; if invalid, attempt one repair; else escalate.
6. Apply SafetyPolicy to decide draft vs auto-send vs escalate.
7. Persist full audit: retrieval set, tools, model metadata, decision, output.

### Safety gates
SafetyPolicy is code, not “vibes”. It blocks auto-send on:
- refund demanded and order not found
- legal / chargeback threats
- harassment/abuse
- confidence below threshold
- weak retrieval
- requests outside policy / exceptions
Outputs:
- `allow_auto_send` boolean
- reasons array
- recommended_action: draft_only | escalate | ask_more_info

### Analytics (MVP)
- Tickets/day
- Auto-send rate
- Escalation rate
- Top intents
- No-answer queries
- Avg first response time

## Integrations (MVP)
### Shopify
- Product sync into knowledge docs.
- Policy sync if accessible.
- Order lookup by order number + customer email (cached).
- Shopify API rate limiting + retries.

### Email
- IMAP polling ingestion (works now).
- Webhook adapter stub for SendGrid/Mailgun (future).
- Outbound email via SMTP (MVP) with ability to “send approved draft”.

## Admin portal (MVP)
- Auth
- Store setup & integrations
- Ticket inbox + detail viewer
  - messages
  - agent run viewer (citations + tool log + safety decision)
- Knowledge manager (FAQ/manual) + reindex trigger
- Settings: auto-send toggle + thresholds + retention
- Analytics overview
- Widget preview

## Definition of Done (MVP)
Local dev on Docker Compose:
- Admin portal loads; user can create a store; add knowledge; reindex.
- Widget preview works and can chat; tickets created; citations stored internally.
- Shopify order lookup works via credentials or demo/fixtures.
- IMAP ingestion creates tickets and drafts replies.
- Auto-send is OFF by default and only sends when SafetyPolicy allows.
- CI passes: backend lint/tests + frontend/widget build + e2e baseline.

