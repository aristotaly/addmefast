export interface User {
  id: string;
  email: string;
  name: string | null;
  role: "owner" | "admin" | "agent";
}

export interface Store {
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

export interface Ticket {
  id: string;
  channel: "chat" | "email";
  status: "open" | "pending_customer" | "pending_agent" | "resolved" | "escalated";
  priority: "low" | "normal" | "high" | "urgent";
  subject: string | null;
  risk_flag: boolean;
  risk_reason: string | null;
  customer: Customer | null;
  created_at: string;
  updated_at: string;
}

export interface Customer {
  id: string;
  email: string;
  name: string | null;
}

export interface Message {
  id: string;
  sender_type: "customer" | "agent" | "admin" | "system";
  content: string;
  metadata_json: Record<string, unknown> | null;
  created_at: string;
}

export interface AgentRun {
  id: string;
  model_name: string;
  intent: string | null;
  confidence: number | null;
  escalate: boolean;
  escalate_reason: string | null;
  safety_decision_json: {
    allow_auto_send: boolean;
    reasons: string[];
  } | null;
  retrieved_chunks_json: Array<{
    chunk_id: string;
    snippet: string;
    similarity: number;
  }> | null;
  tool_calls_json: Array<{
    tool: string;
    input: Record<string, unknown>;
    result: Record<string, unknown>;
  }> | null;
  output_json: {
    customer_message: string;
    internal_notes: string;
    citations: Array<{
      chunk_id: string;
      snippet: string;
      source: string;
    }>;
  } | null;
  created_at: string;
}

export interface KnowledgeDocument {
  id: string;
  source_type: "product" | "policy" | "faq" | "manual";
  title: string;
  content: string;
  version: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Analytics {
  tickets_today: number;
  tickets_week: number;
  tickets_month: number;
  auto_send_rate: number;
  escalation_rate: number;
  avg_first_response_seconds: number | null;
  resolution_rate: number;
  intent_distribution: Record<string, number>;
}
