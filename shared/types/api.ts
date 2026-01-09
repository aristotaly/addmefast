/**
 * Shared API types for ShopAssist Autopilot
 * These types are used by both frontend and backend
 */

// Enums
export type UserRole = "owner" | "admin" | "agent";
export type TicketChannel = "chat" | "email";
export type TicketStatus = "open" | "pending_customer" | "pending_agent" | "resolved" | "escalated";
export type TicketPriority = "low" | "normal" | "high" | "urgent";
export type MessageSenderType = "customer" | "agent" | "admin" | "system";
export type KnowledgeSourceType = "product" | "policy" | "faq" | "manual";
export type ReturnEligibilityStatus = "eligible" | "not_eligible" | "pending_review";
export type EmailStatus = "draft" | "sent" | "failed";

// Auth
export interface UserCreate {
  email: string;
  password: string;
  name?: string;
}

export interface UserLogin {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface UserResponse {
  id: string;
  email: string;
  name: string | null;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

// Store
export interface StoreCreate {
  name: string;
  domain?: string;
}

export interface StoreResponse {
  id: string;
  name: string;
  domain: string | null;
  store_key: string;
  settings_json: StoreSettings;
  created_at: string;
  updated_at: string;
}

export interface StoreSettings {
  auto_send_enabled: boolean;
  min_confidence_autosend: number;
  min_similarity_threshold: number;
  refund_sensitive_mode: boolean;
  always_escalate_intents: string[];
  retention_days: number;
}

// Ticket
export interface TicketResponse {
  id: string;
  channel: TicketChannel;
  status: TicketStatus;
  priority: TicketPriority;
  subject: string | null;
  risk_flag: boolean;
  risk_reason: string | null;
  assigned_to: string | null;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
  customer: CustomerResponse | null;
}

export interface TicketDetailResponse extends TicketResponse {
  messages: MessageResponse[];
  agent_runs: AgentRunResponse[];
}

export interface TicketListResponse {
  items: TicketResponse[];
  total: number;
  page: number;
  page_size: number;
}

// Customer
export interface CustomerResponse {
  id: string;
  email: string;
  name: string | null;
  created_at: string;
}

// Message
export interface MessageResponse {
  id: string;
  sender_type: MessageSenderType;
  content: string;
  metadata_json: Record<string, unknown> | null;
  created_at: string;
}

// Knowledge
export interface KnowledgeDocumentResponse {
  id: string;
  source_type: KnowledgeSourceType;
  source_id: string | null;
  title: string;
  content: string;
  version: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// Agent
export interface AgentRunResponse {
  id: string;
  model_name: string;
  intent: string | null;
  confidence: number | null;
  escalate: boolean;
  escalate_reason: string | null;
  safety_decision_json: SafetyDecision | null;
  retrieved_chunks_json: RetrievedChunk[] | null;
  tool_calls_json: ToolCall[] | null;
  output_json: AgentOutput | null;
  created_at: string;
}

export interface SafetyDecision {
  allow_auto_send: boolean;
  reasons: string[];
  recommended_action: "draft_only" | "escalate" | "ask_more_info";
}

export interface RetrievedChunk {
  chunk_id: string;
  snippet: string;
  similarity: number;
  source: string;
}

export interface ToolCall {
  tool: string;
  input: Record<string, unknown>;
  result: Record<string, unknown>;
  success: boolean;
}

export interface AgentOutput {
  customer_message: string;
  internal_notes: string;
  actions_taken: ActionTaken[];
  citations: Citation[];
  confidence: number;
  escalate: boolean;
  escalate_reason: string | null;
}

export interface ActionTaken {
  action: string;
  details: Record<string, unknown>;
}

export interface Citation {
  chunk_id: string;
  snippet: string;
  source: string;
}

// Widget
export interface WidgetSessionResponse {
  session_id: string;
  ticket_id: string | null;
}

export interface WidgetMessageRequest {
  session_id: string;
  message: string;
  customer_email?: string;
  order_number?: string;
}

export interface WidgetMessageResponse {
  message: string;
  citations: Citation[];
  actions: ActionTaken[];
  requires_info: {
    email: boolean;
    order_number: boolean;
  } | null;
}

// Analytics
export interface AnalyticsOverviewResponse {
  tickets_today: number;
  tickets_week: number;
  tickets_month: number;
  auto_send_rate: number;
  escalation_rate: number;
  avg_first_response_seconds: number | null;
  resolution_rate: number;
  intent_distribution: Record<string, number>;
}

// Error
export interface ErrorResponse {
  detail: string;
  code?: string;
  request_id?: string;
}
