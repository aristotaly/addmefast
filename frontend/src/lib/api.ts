const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";

interface ApiError {
  detail: string;
  code?: string;
}

class ApiClient {
  private baseUrl: string;
  private token: string | null = null;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  setToken(token: string | null) {
    this.token = token;
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const headers: HeadersInit = {
      "Content-Type": "application/json",
      ...options.headers,
    };

    if (this.token) {
      headers["Authorization"] = `Bearer ${this.token}`;
    }

    const response = await fetch(`${this.baseUrl}${endpoint}`, {
      ...options,
      headers,
    });

    if (!response.ok) {
      const error: ApiError = await response.json().catch(() => ({
        detail: "An unknown error occurred",
      }));
      throw new Error(error.detail);
    }

    if (response.status === 204) {
      return undefined as T;
    }

    return response.json();
  }

  // Auth
  async register(email: string, password: string, name?: string) {
    return this.request<{ id: string; email: string }>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, name }),
    });
  }

  async login(email: string, password: string) {
    return this.request<{
      access_token: string;
      refresh_token: string;
    }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  }

  async getMe() {
    return this.request<{
      id: string;
      email: string;
      name: string | null;
      role: string;
    }>("/auth/me");
  }

  // Stores
  async createStore(name: string, domain?: string) {
    return this.request<{
      id: string;
      name: string;
      store_key: string;
    }>("/stores", {
      method: "POST",
      body: JSON.stringify({ name, domain }),
    });
  }

  async listStores() {
    return this.request<
      Array<{
        id: string;
        name: string;
        domain: string | null;
        store_key: string;
      }>
    >("/stores");
  }

  async getStore(storeId: string) {
    return this.request<{
      id: string;
      name: string;
      domain: string | null;
      store_key: string;
      settings_json: Record<string, unknown>;
    }>(`/stores/${storeId}`);
  }

  // Tickets
  async listTickets(storeId: string, params?: { page?: number; status?: string }) {
    const searchParams = new URLSearchParams();
    if (params?.page) searchParams.set("page", String(params.page));
    if (params?.status) searchParams.set("status", params.status);
    
    const query = searchParams.toString();
    return this.request<{
      items: Array<{
        id: string;
        channel: string;
        status: string;
        subject: string | null;
        created_at: string;
      }>;
      total: number;
      page: number;
      page_size: number;
    }>(`/stores/${storeId}/tickets${query ? `?${query}` : ""}`);
  }

  async getTicket(ticketId: string) {
    return this.request<{
      id: string;
      channel: string;
      status: string;
      subject: string | null;
      messages: Array<{
        id: string;
        sender_type: string;
        content: string;
        created_at: string;
      }>;
      agent_runs: Array<{
        id: string;
        intent: string | null;
        confidence: number | null;
        citations: unknown[];
      }>;
    }>(`/tickets/${ticketId}`);
  }

  // Knowledge
  async listKnowledgeDocs(storeId: string) {
    return this.request<
      Array<{
        id: string;
        source_type: string;
        title: string;
        content: string;
      }>
    >(`/stores/${storeId}/knowledge/docs`);
  }

  async createKnowledgeDoc(
    storeId: string,
    data: { title: string; content: string; source_type?: string }
  ) {
    return this.request<{ id: string; title: string }>(
      `/stores/${storeId}/knowledge/docs`,
      {
        method: "POST",
        body: JSON.stringify(data),
      }
    );
  }

  // Analytics
  async getAnalytics(storeId: string) {
    return this.request<{
      tickets_today: number;
      tickets_week: number;
      tickets_month: number;
      auto_send_rate: number;
      escalation_rate: number;
      resolution_rate: number;
      intent_distribution: Record<string, number>;
    }>(`/stores/${storeId}/analytics/overview`);
  }
}

export const api = new ApiClient(API_BASE_URL);
