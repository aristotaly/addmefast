# ShopAssist Autopilot - Product Specification

## Product Overview

ShopAssist Autopilot is an AI-powered customer support automation platform for e-commerce stores. It handles customer inquiries across email and chat channels, provides accurate answers grounded in store knowledge, and automates common workflows like order status checks and returns processing.

## Target Users

### Primary: E-commerce Store Owners
- Small to medium Shopify stores
- Limited support staff or solo operators
- Need to reduce support burden while maintaining quality

### Secondary: Customer Support Agents
- Work alongside AI to handle complex cases
- Review and approve AI-drafted responses
- Manage escalated tickets

## Core Value Propositions

1. **Grounded Responses**: Every answer is based on actual store policies, FAQs, and order data
2. **Transparent AI**: Full audit trail showing why the AI answered the way it did
3. **Safe Automation**: Smart auto-send with multiple safety gates
4. **Human Control**: Easy override and approval workflows
5. **Multi-Channel**: Email and chat in one unified inbox

## User Flows

### Flow A: Store Connection & Setup

```
1. Admin signs up with email/password
2. Creates new store with name and domain
3. Connects Shopify:
   - Enters Shopify store domain
   - Provides Admin API access token (private app)
   - System validates connection
4. Initial sync triggers:
   - Products imported → converted to knowledge
   - Policies imported (if accessible)
5. Admin adds custom knowledge:
   - FAQ pages (markdown editor)
   - Return policy overrides
   - Shipping information
6. System builds search index:
   - Chunks documents
   - Generates embeddings
   - Creates vector index
7. Admin configures widget:
   - Customize colors/branding
   - Copy embed code
8. Widget goes live on store
```

### Flow B: Chat Widget Interaction

```
Customer Journey:
1. Opens chat widget on store website
2. Types: "Where is my order?"
3. Widget prompts: "Please provide your order number and email"
4. Customer provides: "#1234, john@example.com"
5. System:
   - Looks up order in Shopify
   - Finds fulfillment status
   - Retrieves tracking info
6. Response: "Your order #1234 was shipped on [date] via [carrier]. 
   Track here: [link]. Expected delivery: [date]"
7. Conversation stored as ticket with full audit trail

Internal Processing:
- Intent classified: order_status
- Tool called: shopify_order_lookup
- Knowledge retrieved: shipping FAQ chunks
- Safety check: passed (factual, order verified)
- Confidence: 0.92
```

### Flow C: Returns Processing

```
Customer Journey:
1. Customer: "I want to return the blue sweater from order #5678"
2. System collects:
   - Order verified via Shopify
   - Item identified in order
   - Asks: "What's the reason for return?"
3. Customer: "Doesn't fit"
4. System evaluates eligibility:
   - Order date: 10 days ago (within 30-day window)
   - Item not marked final sale
   - Returns enabled for category
5. Response: "Your return is approved! Here's what to do next:
   1. Pack the sweater in original packaging
   2. Print this return label: [link]
   3. Drop off at any [carrier] location
   We'll process your refund within 3-5 days of receiving the item."
6. ReturnRequest created in system
7. Ticket marked: pending_customer

Internal Processing:
- Intent: returns
- Tools: order_lookup, returns_eligibility_check
- Knowledge: return policy chunks cited
- Safety: order verified, within policy → auto-response allowed
```

### Flow D: Email Support Pipeline

```
Inbound Email Flow:
1. Customer emails support@store.com
2. IMAP poller fetches email (every 60s default)
3. Email parsed:
   - Extract from, subject, body
   - Strip signatures, quoted replies
4. Ticket created with customer record
5. Agent orchestrator runs:
   - Classify intent
   - Retrieve knowledge
   - Call tools if needed
   - Generate draft response
6. Draft appears in admin inbox with:
   - Proposed response
   - Citations from knowledge base
   - Tool call logs
   - Safety decision
   - Confidence score
7. Admin options:
   - Send as-is
   - Edit and send
   - Reply manually
   - Escalate

Auto-Send Flow (if enabled):
1. Same as above, but step 7 replaced:
2. Safety policy evaluates:
   - Confidence >= 0.80
   - Intent not in escalate list
   - No refund demands without order
   - No threats detected
3. If all pass: auto-send via SMTP
4. If any fail: remain as draft for review
```

## Feature Specifications

### 1. Knowledge Management

#### 1.1 Knowledge Sources
| Source Type | Auto-Sync | Manual Entry |
|-------------|-----------|--------------|
| Shopify Products | ✓ | - |
| Shopify Policies | ✓ | - |
| FAQ Pages | - | ✓ |
| Custom Policies | - | ✓ |

#### 1.2 Document Editor
- Markdown editor for FAQ/policy pages
- Title and content fields
- Source type tagging
- Version history (simple, stores previous version)

#### 1.3 Indexing Pipeline
- Automatic chunking: 300-800 tokens, 50 token overlap
- Embedding generation: sentence-transformers (local) or OpenAI
- Vector storage: pgvector in PostgreSQL
- Keyword index: PostgreSQL tsvector

#### 1.4 Admin Actions
- Add/edit/delete documents
- Trigger full reindex
- View "no answer" queries for gap analysis

### 2. Ticketing System

#### 2.1 Ticket Properties
| Field | Type | Description |
|-------|------|-------------|
| ID | UUID | Unique identifier |
| Channel | Enum | chat, email |
| Status | Enum | open, pending_customer, pending_agent, resolved, escalated |
| Priority | Enum | low, normal, high, urgent |
| Risk Flag | Boolean | High-risk customer indicator |
| Risk Reason | Text | Why flagged (angry, refund, legal) |
| Subject | Text | Email subject or chat summary |
| Assigned To | FK User | Agent assigned |

#### 2.2 Status Transitions
```
                    ┌──────────────┐
                    │    open      │
                    └──────┬───────┘
                           │
         ┌─────────────────┼─────────────────┐
         ▼                 ▼                 ▼
┌────────────────┐ ┌───────────────┐ ┌──────────────┐
│pending_customer│ │ pending_agent │ │  escalated   │
└────────┬───────┘ └───────┬───────┘ └──────────────┘
         │                 │
         └────────┬────────┘
                  ▼
           ┌──────────────┐
           │   resolved   │
           └──────────────┘
```

#### 2.3 Message Types
- `customer`: Inbound from customer
- `agent`: AI-generated response
- `admin`: Human agent response
- `system`: Status changes, tool results

### 3. AI Agent Orchestrator

#### 3.1 Processing Pipeline
```
Input: Customer message + context

Step 1: Intent Classification
├── order_status
├── returns
├── shipping_policy
├── refund_policy
├── product_question
├── discount_request
├── complaint
└── other

Step 2: Tool Execution (if needed)
├── shopify_order_lookup
├── returns_eligibility_check
└── (future: more tools)

Step 3: Knowledge Retrieval
├── Hybrid search (BM25 + vector)
├── Top-K chunks (default 5)
└── Similarity threshold check

Step 4: Response Generation
├── Strict JSON output schema
├── Customer message
├── Internal notes
├── Citations
└── Confidence score

Step 5: Safety Evaluation
├── Intent safety check
├── Confidence threshold
├── Threat detection
├── Order verification
└── Knowledge quality

Step 6: Action Decision
├── auto_send (if safe)
├── draft_only (default)
└── escalate (if risky)

Output: AgentRun record with full audit
```

#### 3.2 Response Schema
```json
{
  "customer_message": "string - response to customer",
  "internal_notes": "string - notes for agent",
  "actions_taken": [
    {"tool": "order_lookup", "result": "found", "order_id": "1234"}
  ],
  "citations": [
    {"chunk_id": "uuid", "snippet": "relevant text", "source": "Return Policy"}
  ],
  "confidence": 0.85,
  "escalate": false,
  "escalate_reason": null
}
```

### 4. Safety Policy

#### 4.1 Auto-Send Conditions
All must be true:
- [ ] `auto_send_enabled` is true in store settings
- [ ] Confidence >= `min_confidence_autosend` (default 0.80)
- [ ] Intent not in `always_escalate_intents`
- [ ] No refund demand without verified order
- [ ] No legal/chargeback threats detected
- [ ] No abusive language detected
- [ ] At least one chunk above similarity threshold

#### 4.2 Force Escalation Triggers
- Legal threat keywords detected
- Chargeback mention
- Explicit escalation request
- Repeated contact (>3 messages same issue)
- Very angry sentiment

#### 4.3 Safety Decision Output
```json
{
  "allow_auto_send": false,
  "reasons": [
    "Confidence 0.65 below threshold 0.80",
    "Refund demanded without verified order"
  ],
  "recommended_action": "draft_only"
}
```

### 5. Shopify Integration

#### 5.1 Connection Method (MVP)
- Private app with Admin API access token
- Required scopes: read_products, read_orders, read_policies

#### 5.2 Sync Operations
| Operation | Trigger | Data |
|-----------|---------|------|
| Products Sync | Manual/Schedule | title, description, variants, tags, images |
| Policies Sync | Manual/Schedule | refund, shipping, privacy, terms |
| Order Lookup | On-demand | status, fulfillments, tracking |

#### 5.3 Rate Limiting
- Shopify limit: 2 calls/second (bucket)
- Implementation: Token bucket with Redis
- Retry with exponential backoff

### 6. Widget

#### 6.1 Embed Code
```html
<script 
  src="https://app.shopassist.ai/widget.js" 
  data-store="STORE_KEY"
  data-position="bottom-right"
  data-primary-color="#4F46E5"
></script>
```

#### 6.2 Features
- Floating button (position configurable)
- Slide-out chat panel
- Session persistence (localStorage)
- Email collection when needed
- Typing indicators
- Message timestamps
- Minimal branding

#### 6.3 Configuration Options
| Option | Default | Description |
|--------|---------|-------------|
| position | bottom-right | Button position |
| primary_color | #4F46E5 | Brand color |
| greeting | "Hi! How can I help?" | Initial message |
| collect_email | true | Ask for email |

### 7. Email Pipeline

#### 7.1 IMAP Configuration
| Setting | Description |
|---------|-------------|
| Host | IMAP server hostname |
| Port | 993 (SSL) or 143 (TLS) |
| Username | Email address |
| Password | Email password (encrypted) |
| Folder | INBOX |
| Poll Interval | 60 seconds |

#### 7.2 Email Processing
1. Connect to IMAP server
2. Fetch UNSEEN messages since last UID
3. Parse each email:
   - Extract From, Subject, Body
   - Handle HTML (convert to text)
   - Strip signatures and quoted replies
4. Match or create customer record
5. Create ticket with first message
6. Run agent orchestrator

### 8. Analytics Dashboard

#### 8.1 Overview Metrics
- Tickets today/week/month
- Auto-send rate (%)
- Escalation rate (%)
- Average first response time
- Resolution rate

#### 8.2 Intent Distribution
- Pie chart of intent types
- Trend over time

#### 8.3 Gap Analysis
- "No answer" queries list
- Low confidence responses
- Most escalated topics

### 9. Admin Settings

#### 9.1 Automation Settings
| Setting | Default | Description |
|---------|---------|-------------|
| auto_send_enabled | false | Enable auto-send |
| min_confidence_autosend | 0.80 | Confidence threshold |
| min_similarity_threshold | 0.25 | RAG quality threshold |
| refund_sensitive_mode | true | Never auto-send refunds |
| always_escalate_intents | [complaint, legal_threat] | Force escalation |

#### 9.2 Widget Settings
- Colors and branding
- Greeting message
- Position

#### 9.3 Data Retention
- Retention period (days)
- Auto-delete old conversations

## Technical Requirements

### Performance
- API response time: < 500ms (p95)
- Widget load time: < 200ms
- Agent response time: < 5s (including LLM)

### Scalability
- Multi-tenant: 1000+ stores
- Concurrent chats: 100+ per store
- Message volume: 10,000+ per day total

### Reliability
- Uptime target: 99.9%
- Graceful degradation if LLM unavailable
- Email polling continues independently

## Data Model Summary

### Core Entities
- **User**: Admin users with roles
- **Store**: Multi-tenant store container
- **Customer**: Store customers (email, name)
- **Ticket**: Support conversation
- **Message**: Individual messages in ticket

### Integration Entities
- **StoreIntegrationShopify**: Shopify connection
- **EmailAccount**: IMAP configuration
- **OrdersCache**: Cached Shopify orders

### Knowledge Entities
- **KnowledgeDocument**: Source documents
- **KnowledgeChunk**: Chunked text with embeddings

### Audit Entities
- **AgentRun**: Full AI response audit
- **ReturnRequest**: Return processing records
- **OutboundEmail**: Email sending log

## Security Requirements

1. **Authentication**: JWT with refresh tokens
2. **Authorization**: Store-level isolation
3. **Encryption**: Fernet for secrets at rest
4. **PII**: Minimal storage, email hashing
5. **Rate Limiting**: Per-IP and per-store
6. **Input Validation**: Pydantic + sanitization
7. **Audit Logging**: All admin actions logged

## Non-Functional Requirements

1. **Grounded Only**: Never hallucinate - cite sources or escalate
2. **Human Override**: All AI decisions reversible
3. **Transparent**: Full audit trail for compliance
4. **Privacy-First**: Minimal PII, configurable retention
5. **Multi-Tenant**: Secure store isolation
