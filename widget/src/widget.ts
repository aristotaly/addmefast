/**
 * ShopAssist Chat Widget
 * Embeddable chat widget for customer support
 */

interface WidgetConfig {
  storeKey: string;
  position?: "bottom-right" | "bottom-left";
  primaryColor?: string;
  greeting?: string;
  apiBaseUrl?: string;
}

interface Message {
  id: string;
  sender: "customer" | "agent";
  content: string;
  timestamp: string;
}

interface WidgetSession {
  sessionId: string;
  ticketId: string | null;
}

class ShopAssistWidget {
  private config: Required<WidgetConfig>;
  private container: HTMLDivElement | null = null;
  private isOpen = false;
  private session: WidgetSession | null = null;
  private messages: Message[] = [];

  constructor(config: WidgetConfig) {
    this.config = {
      storeKey: config.storeKey,
      position: config.position || "bottom-right",
      primaryColor: config.primaryColor || "#4F46E5",
      greeting: config.greeting || "Hi! How can I help you today?",
      apiBaseUrl: config.apiBaseUrl || "https://api.shopassist.ai/api/v1",
    };

    this.init();
  }

  private async init(): Promise<void> {
    // Create container
    this.container = document.createElement("div");
    this.container.id = "shopassist-widget";
    this.container.innerHTML = this.getWidgetHTML();
    document.body.appendChild(this.container);

    // Add styles
    this.injectStyles();

    // Attach event listeners
    this.attachEventListeners();

    // Initialize session
    await this.initSession();

    // Load chat history if session exists
    if (this.session?.ticketId) {
      await this.loadHistory();
    }
  }

  private getWidgetHTML(): string {
    const positionClass =
      this.config.position === "bottom-left" ? "left-4" : "right-4";

    return `
      <div class="sa-widget-container ${positionClass}">
        <!-- Toggle Button -->
        <button class="sa-toggle-btn" id="sa-toggle">
          <svg class="sa-icon-chat" viewBox="0 0 24 24" fill="currentColor">
            <path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm0 14H6l-2 2V4h16v12z"/>
          </svg>
          <svg class="sa-icon-close hidden" viewBox="0 0 24 24" fill="currentColor">
            <path d="M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z"/>
          </svg>
        </button>

        <!-- Chat Window -->
        <div class="sa-chat-window hidden" id="sa-chat">
          <div class="sa-chat-header">
            <h3>Support Chat</h3>
            <span class="sa-status">Online</span>
          </div>
          
          <div class="sa-chat-messages" id="sa-messages">
            <div class="sa-message sa-agent">
              <p>${this.escapeHtml(this.config.greeting)}</p>
            </div>
          </div>

          <div class="sa-chat-input">
            <input 
              type="text" 
              id="sa-input" 
              placeholder="Type your message..."
              autocomplete="off"
            />
            <button id="sa-send">
              <svg viewBox="0 0 24 24" fill="currentColor">
                <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/>
              </svg>
            </button>
          </div>
        </div>
      </div>
    `;
  }

  private injectStyles(): void {
    const style = document.createElement("style");
    style.textContent = `
      .sa-widget-container {
        position: fixed;
        bottom: 20px;
        z-index: 999999;
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      }

      .sa-toggle-btn {
        width: 56px;
        height: 56px;
        border-radius: 50%;
        background: ${this.config.primaryColor};
        border: none;
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        transition: transform 0.2s, box-shadow 0.2s;
      }

      .sa-toggle-btn:hover {
        transform: scale(1.05);
        box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2);
      }

      .sa-toggle-btn svg {
        width: 24px;
        height: 24px;
        color: white;
      }

      .sa-chat-window {
        position: absolute;
        bottom: 70px;
        right: 0;
        width: 360px;
        height: 500px;
        background: white;
        border-radius: 12px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
        display: flex;
        flex-direction: column;
        overflow: hidden;
      }

      .sa-chat-header {
        background: ${this.config.primaryColor};
        color: white;
        padding: 16px;
        display: flex;
        justify-content: space-between;
        align-items: center;
      }

      .sa-chat-header h3 {
        margin: 0;
        font-size: 16px;
        font-weight: 600;
      }

      .sa-status {
        font-size: 12px;
        opacity: 0.9;
      }

      .sa-chat-messages {
        flex: 1;
        overflow-y: auto;
        padding: 16px;
        display: flex;
        flex-direction: column;
        gap: 12px;
      }

      .sa-message {
        max-width: 80%;
        padding: 10px 14px;
        border-radius: 16px;
        font-size: 14px;
        line-height: 1.4;
      }

      .sa-message p {
        margin: 0;
      }

      .sa-message.sa-customer {
        align-self: flex-end;
        background: ${this.config.primaryColor};
        color: white;
        border-bottom-right-radius: 4px;
      }

      .sa-message.sa-agent {
        align-self: flex-start;
        background: #f0f0f0;
        color: #333;
        border-bottom-left-radius: 4px;
      }

      .sa-chat-input {
        padding: 12px;
        border-top: 1px solid #eee;
        display: flex;
        gap: 8px;
      }

      .sa-chat-input input {
        flex: 1;
        padding: 10px 14px;
        border: 1px solid #ddd;
        border-radius: 24px;
        font-size: 14px;
        outline: none;
        transition: border-color 0.2s;
      }

      .sa-chat-input input:focus {
        border-color: ${this.config.primaryColor};
      }

      .sa-chat-input button {
        width: 40px;
        height: 40px;
        border-radius: 50%;
        background: ${this.config.primaryColor};
        border: none;
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: opacity 0.2s;
      }

      .sa-chat-input button:hover {
        opacity: 0.9;
      }

      .sa-chat-input button svg {
        width: 18px;
        height: 18px;
        color: white;
      }

      .hidden {
        display: none !important;
      }

      .sa-typing {
        display: flex;
        gap: 4px;
        padding: 10px 14px;
      }

      .sa-typing span {
        width: 8px;
        height: 8px;
        background: #999;
        border-radius: 50%;
        animation: typing 1.4s infinite;
      }

      .sa-typing span:nth-child(2) {
        animation-delay: 0.2s;
      }

      .sa-typing span:nth-child(3) {
        animation-delay: 0.4s;
      }

      @keyframes typing {
        0%, 60%, 100% {
          transform: translateY(0);
        }
        30% {
          transform: translateY(-4px);
        }
      }
    `;
    document.head.appendChild(style);
  }

  private attachEventListeners(): void {
    const toggle = document.getElementById("sa-toggle");
    const input = document.getElementById("sa-input") as HTMLInputElement;
    const send = document.getElementById("sa-send");

    toggle?.addEventListener("click", () => this.toggle());
    send?.addEventListener("click", () => this.sendMessage());
    input?.addEventListener("keypress", (e) => {
      if (e.key === "Enter") this.sendMessage();
    });
  }

  private toggle(): void {
    this.isOpen = !this.isOpen;
    const chat = document.getElementById("sa-chat");
    const iconChat = document.querySelector(".sa-icon-chat");
    const iconClose = document.querySelector(".sa-icon-close");

    if (this.isOpen) {
      chat?.classList.remove("hidden");
      iconChat?.classList.add("hidden");
      iconClose?.classList.remove("hidden");
    } else {
      chat?.classList.add("hidden");
      iconChat?.classList.remove("hidden");
      iconClose?.classList.add("hidden");
    }
  }

  private async initSession(): Promise<void> {
    // Check for existing session in localStorage
    const storedSession = localStorage.getItem(
      `sa_session_${this.config.storeKey}`
    );
    if (storedSession) {
      this.session = JSON.parse(storedSession);
      return;
    }

    try {
      const response = await fetch(
        `${this.config.apiBaseUrl}/widget/${this.config.storeKey}/session`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({}),
        }
      );

      if (response.ok) {
        const data = await response.json();
        this.session = {
          sessionId: data.session_id,
          ticketId: data.ticket_id,
        };
        localStorage.setItem(
          `sa_session_${this.config.storeKey}`,
          JSON.stringify(this.session)
        );
      }
    } catch (error) {
      console.error("Failed to initialize session:", error);
    }
  }

  private async loadHistory(): Promise<void> {
    if (!this.session?.sessionId) return;

    try {
      const response = await fetch(
        `${this.config.apiBaseUrl}/widget/${this.config.storeKey}/history/${this.session.sessionId}`
      );

      if (response.ok) {
        const messages = await response.json();
        this.messages = messages;
        this.renderMessages();
      }
    } catch (error) {
      console.error("Failed to load history:", error);
    }
  }

  private async sendMessage(): Promise<void> {
    const input = document.getElementById("sa-input") as HTMLInputElement;
    const message = input.value.trim();

    if (!message || !this.session) return;

    // Clear input
    input.value = "";

    // Add message to UI
    this.addMessage({
      id: Date.now().toString(),
      sender: "customer",
      content: message,
      timestamp: new Date().toISOString(),
    });

    // Show typing indicator
    this.showTyping();

    try {
      const response = await fetch(
        `${this.config.apiBaseUrl}/widget/${this.config.storeKey}/message`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            session_id: this.session.sessionId,
            message: message,
          }),
        }
      );

      this.hideTyping();

      if (response.ok) {
        const data = await response.json();
        this.addMessage({
          id: Date.now().toString(),
          sender: "agent",
          content: data.message,
          timestamp: new Date().toISOString(),
        });

        // Handle info requests
        if (data.requires_info) {
          // Could prompt for email/order number
        }
      }
    } catch (error) {
      this.hideTyping();
      console.error("Failed to send message:", error);
      this.addMessage({
        id: Date.now().toString(),
        sender: "agent",
        content: "Sorry, something went wrong. Please try again.",
        timestamp: new Date().toISOString(),
      });
    }
  }

  private addMessage(message: Message): void {
    this.messages.push(message);
    this.renderMessages();
  }

  private renderMessages(): void {
    const container = document.getElementById("sa-messages");
    if (!container) return;

    // Keep greeting as first message
    let html = `
      <div class="sa-message sa-agent">
        <p>${this.escapeHtml(this.config.greeting)}</p>
      </div>
    `;

    for (const msg of this.messages) {
      const senderClass = msg.sender === "customer" ? "sa-customer" : "sa-agent";
      html += `
        <div class="sa-message ${senderClass}">
          <p>${this.escapeHtml(msg.content)}</p>
        </div>
      `;
    }

    container.innerHTML = html;
    container.scrollTop = container.scrollHeight;
  }

  private showTyping(): void {
    const container = document.getElementById("sa-messages");
    if (!container) return;

    const typing = document.createElement("div");
    typing.className = "sa-message sa-agent sa-typing-indicator";
    typing.innerHTML = `
      <div class="sa-typing">
        <span></span>
        <span></span>
        <span></span>
      </div>
    `;
    container.appendChild(typing);
    container.scrollTop = container.scrollHeight;
  }

  private hideTyping(): void {
    const typing = document.querySelector(".sa-typing-indicator");
    typing?.remove();
  }

  private escapeHtml(text: string): string {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
  }
}

// Auto-initialize from script tag
(function () {
  const script = document.currentScript as HTMLScriptElement;
  if (script) {
    const storeKey = script.getAttribute("data-store");
    const position = script.getAttribute("data-position") as
      | "bottom-right"
      | "bottom-left"
      | undefined;
    const primaryColor = script.getAttribute("data-primary-color") || undefined;
    const greeting = script.getAttribute("data-greeting") || undefined;

    if (storeKey) {
      new ShopAssistWidget({
        storeKey,
        position,
        primaryColor,
        greeting,
      });
    } else {
      console.error("ShopAssist Widget: data-store attribute is required");
    }
  }
})();

// Export for manual initialization
(window as any).ShopAssistWidget = ShopAssistWidget;
