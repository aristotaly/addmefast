from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserPublic(BaseModel):
    id: uuid.UUID
    email: EmailStr
    role: str
    created_at: datetime


class StoreCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    domain: str | None = Field(default=None, max_length=255)


class StorePublic(BaseModel):
    id: uuid.UUID
    owner_user_id: uuid.UUID
    name: str
    domain: str | None
    store_key: str
    created_at: datetime


class TicketCreateRequest(BaseModel):
    channel: str = Field(pattern="^(chat|email)$")
    subject: str | None = Field(default=None, max_length=300)
    customer_email: EmailStr | None = None
    customer_name: str | None = Field(default=None, max_length=200)
    initial_message: str | None = None


class TicketPublic(BaseModel):
    id: uuid.UUID
    store_id: uuid.UUID
    customer_id: uuid.UUID | None
    channel: str
    status: str
    priority: int
    subject: str | None
    assigned_to: uuid.UUID | None
    risk_flag: bool
    risk_reason: str | None
    created_at: datetime
    updated_at: datetime


class MessageCreateRequest(BaseModel):
    sender_type: str = Field(pattern="^(admin|customer|agent|system)$")
    content: str = Field(min_length=1)
    metadata_json: dict = Field(default_factory=dict)


class MessagePublic(BaseModel):
    id: uuid.UUID
    ticket_id: uuid.UUID
    sender_type: str
    content: str
    created_at: datetime
    metadata_json: dict


class TicketDetail(BaseModel):
    ticket: TicketPublic
    messages: list[MessagePublic]


class KnowledgeDocCreateRequest(BaseModel):
    source_type: str = Field(pattern="^(faq|manual)$")
    title: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1)


class KnowledgeDocUpdateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=300)
    content: str | None = None


class KnowledgeDocPublic(BaseModel):
    id: uuid.UUID
    store_id: uuid.UUID
    source_type: str
    source_id: str | None
    title: str
    content: str
    version: int
    created_at: datetime


class AgentRunRequest(BaseModel):
    customer_message: str = Field(min_length=1)


class AgentRunResponse(BaseModel):
    customer_message: str
    internal_notes: str
    actions_taken: list[str]
    citations: list[dict]
    confidence: float
    escalate: bool
    escalate_reason: str
    safety: dict


class ShopifyConnectRequest(BaseModel):
    shop_domain: str = Field(min_length=3, max_length=255)
    access_token: str = Field(min_length=8)
    scope: str | None = Field(default=None, max_length=500)


class ShopifyStatusResponse(BaseModel):
    connected: bool
    shop_domain: str | None = None
    last_sync_at: datetime | None = None


class EmailAccountCreateRequest(BaseModel):
    imap_host: str
    imap_user: EmailStr
    imap_password: str
    folder: str = "INBOX"
    polling_seconds: int = 60
    enabled: bool = True


class EmailStatusResponse(BaseModel):
    configured: bool
    enabled: bool | None = None
    last_uid: int | None = None


class ReturnsEvaluateRequest(BaseModel):
    order_number: str
    customer_email: EmailStr
    items: list[str] = Field(default_factory=list)
    reason: str = Field(min_length=1)
    condition: str | None = None


class ReturnsEvaluateResponse(BaseModel):
    eligible: bool
    eligibility_status: str
    instructions: str
    citations: list[dict] = Field(default_factory=list)


class StoreSettingsPublic(BaseModel):
    auto_send_enabled: bool
    min_confidence_autosend: float
    min_similarity_threshold: float
    refund_sensitive_mode: bool
    escalation_keywords: list[str]
    always_escalate_intents: list[str]
    retention_days: int


class StoreSettingsUpdateRequest(BaseModel):
    auto_send_enabled: bool | None = None
    min_confidence_autosend: float | None = None
    min_similarity_threshold: float | None = None
    refund_sensitive_mode: bool | None = None
    escalation_keywords: list[str] | None = None
    always_escalate_intents: list[str] | None = None
    retention_days: int | None = None

