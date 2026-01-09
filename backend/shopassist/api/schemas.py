"""Pydantic schemas for API request/response validation."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from shopassist.db.models import (
    EmailStatus,
    KnowledgeSourceType,
    MessageSenderType,
    ReturnEligibilityStatus,
    TicketChannel,
    TicketPriority,
    TicketStatus,
    UserRole,
)


# Base schemas
class BaseSchema(BaseModel):
    """Base schema with common configuration."""

    model_config = ConfigDict(from_attributes=True)


# Auth schemas
class UserCreate(BaseModel):
    """Schema for user registration."""

    email: EmailStr
    password: str = Field(..., min_length=8)
    name: str | None = None


class UserLogin(BaseModel):
    """Schema for user login."""

    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Schema for token response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefresh(BaseModel):
    """Schema for token refresh."""

    refresh_token: str


class UserResponse(BaseSchema):
    """Schema for user response."""

    id: uuid.UUID
    email: str
    name: str | None
    role: UserRole
    is_active: bool
    created_at: datetime


# Store schemas
class StoreCreate(BaseModel):
    """Schema for creating a store."""

    name: str = Field(..., min_length=1, max_length=255)
    domain: str | None = None


class StoreUpdate(BaseModel):
    """Schema for updating a store."""

    name: str | None = Field(None, min_length=1, max_length=255)
    domain: str | None = None
    settings_json: dict[str, Any] | None = None


class StoreResponse(BaseSchema):
    """Schema for store response."""

    id: uuid.UUID
    name: str
    domain: str | None
    store_key: str
    settings_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class StoreSettingsUpdate(BaseModel):
    """Schema for updating store settings."""

    auto_send_enabled: bool | None = None
    min_confidence_autosend: float | None = Field(None, ge=0, le=1)
    min_similarity_threshold: float | None = Field(None, ge=0, le=1)
    refund_sensitive_mode: bool | None = None
    always_escalate_intents: list[str] | None = None
    retention_days: int | None = Field(None, ge=1)


# Shopify schemas
class ShopifyConnect(BaseModel):
    """Schema for connecting Shopify."""

    shop_domain: str = Field(..., pattern=r"^[a-zA-Z0-9\-]+\.myshopify\.com$")
    access_token: str


class ShopifyStatusResponse(BaseModel):
    """Schema for Shopify connection status."""

    connected: bool
    shop_domain: str | None = None
    last_sync_at: datetime | None = None
    sync_status: str | None = None


# Knowledge schemas
class KnowledgeDocumentCreate(BaseModel):
    """Schema for creating a knowledge document."""

    source_type: KnowledgeSourceType = KnowledgeSourceType.FAQ
    title: str = Field(..., min_length=1, max_length=500)
    content: str = Field(..., min_length=1)


class KnowledgeDocumentUpdate(BaseModel):
    """Schema for updating a knowledge document."""

    title: str | None = Field(None, min_length=1, max_length=500)
    content: str | None = Field(None, min_length=1)
    is_active: bool | None = None


class KnowledgeDocumentResponse(BaseSchema):
    """Schema for knowledge document response."""

    id: uuid.UUID
    source_type: KnowledgeSourceType
    source_id: str | None
    title: str
    content: str
    version: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class KnowledgeChunkResponse(BaseSchema):
    """Schema for knowledge chunk response."""

    id: uuid.UUID
    document_id: uuid.UUID
    chunk_index: int
    content: str
    metadata_json: dict[str, Any] | None


class ReindexResponse(BaseModel):
    """Schema for reindex response."""

    status: str
    documents_count: int
    chunks_created: int


# Ticket schemas
class TicketCreate(BaseModel):
    """Schema for creating a ticket manually."""

    channel: TicketChannel = TicketChannel.EMAIL
    subject: str | None = None
    customer_email: EmailStr | None = None
    customer_name: str | None = None
    initial_message: str | None = None


class TicketUpdate(BaseModel):
    """Schema for updating a ticket."""

    status: TicketStatus | None = None
    priority: TicketPriority | None = None
    assigned_to: uuid.UUID | None = None
    risk_flag: bool | None = None
    risk_reason: str | None = None


class TicketResponse(BaseSchema):
    """Schema for ticket response."""

    id: uuid.UUID
    channel: TicketChannel
    status: TicketStatus
    priority: TicketPriority
    subject: str | None
    risk_flag: bool
    risk_reason: str | None
    assigned_to: uuid.UUID | None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    customer: "CustomerResponse | None" = None


class TicketDetailResponse(TicketResponse):
    """Schema for detailed ticket response with messages."""

    messages: list["MessageResponse"] = []
    agent_runs: list["AgentRunResponse"] = []


class TicketListResponse(BaseModel):
    """Schema for paginated ticket list."""

    items: list[TicketResponse]
    total: int
    page: int
    page_size: int


# Message schemas
class MessageCreate(BaseModel):
    """Schema for creating a message."""

    content: str = Field(..., min_length=1)
    sender_type: MessageSenderType = MessageSenderType.ADMIN


class MessageResponse(BaseSchema):
    """Schema for message response."""

    id: uuid.UUID
    sender_type: MessageSenderType
    content: str
    metadata_json: dict[str, Any] | None
    created_at: datetime


# Customer schemas
class CustomerResponse(BaseSchema):
    """Schema for customer response."""

    id: uuid.UUID
    email: str
    name: str | None
    created_at: datetime


# Widget schemas
class WidgetSessionCreate(BaseModel):
    """Schema for creating a widget session."""

    session_id: str | None = None


class WidgetSessionResponse(BaseModel):
    """Schema for widget session response."""

    session_id: str
    ticket_id: uuid.UUID | None = None


class WidgetMessageRequest(BaseModel):
    """Schema for widget message request."""

    session_id: str
    message: str = Field(..., min_length=1)
    customer_email: EmailStr | None = None
    order_number: str | None = None


class WidgetMessageResponse(BaseModel):
    """Schema for widget message response."""

    message: str
    citations: list[dict[str, Any]] = []
    actions: list[dict[str, Any]] = []
    requires_info: dict[str, bool] | None = None


# Agent schemas
class AgentRunRequest(BaseModel):
    """Schema for triggering an agent run."""

    message_id: uuid.UUID | None = None


class AgentRunResponse(BaseSchema):
    """Schema for agent run response."""

    id: uuid.UUID
    model_name: str
    intent: str | None
    confidence: float | None
    escalate: bool
    escalate_reason: str | None
    safety_decision_json: dict[str, Any] | None
    retrieved_chunks_json: list[dict[str, Any]] | None
    tool_calls_json: list[dict[str, Any]] | None
    output_json: dict[str, Any] | None
    created_at: datetime


class AgentDraftResponse(BaseModel):
    """Schema for agent draft response."""

    draft_message: str
    internal_notes: str | None
    citations: list[dict[str, Any]]
    tool_calls: list[dict[str, Any]]
    confidence: float
    allow_auto_send: bool
    safety_reasons: list[str]
    agent_run_id: uuid.UUID


class AgentSendRequest(BaseModel):
    """Schema for sending an agent draft."""

    agent_run_id: uuid.UUID
    modified_message: str | None = None


# Returns schemas
class ReturnEvaluateRequest(BaseModel):
    """Schema for evaluating return eligibility."""

    order_number: str
    customer_email: EmailStr
    items: list[dict[str, Any]]
    reason: str


class ReturnEvaluateResponse(BaseModel):
    """Schema for return evaluation response."""

    eligible: bool
    reason: str
    instructions: str | None = None


class ReturnCreateRequest(BaseModel):
    """Schema for creating a return request."""

    order_number: str
    customer_email: EmailStr
    items: list[dict[str, Any]]
    reason: str


class ReturnRequestResponse(BaseSchema):
    """Schema for return request response."""

    id: uuid.UUID
    order_id: str
    items_json: list[dict[str, Any]]
    reason: str | None
    eligibility_status: ReturnEligibilityStatus
    eligibility_reason: str | None
    instructions: str | None
    created_at: datetime


# Email schemas
class EmailAccountCreate(BaseModel):
    """Schema for creating an email account."""

    imap_host: str
    imap_port: int = 993
    imap_user: str
    imap_password: str
    smtp_host: str | None = None
    smtp_port: int | None = None
    smtp_user: str | None = None
    smtp_password: str | None = None
    folder: str = "INBOX"
    polling_seconds: int = Field(60, ge=30, le=3600)


class EmailAccountResponse(BaseSchema):
    """Schema for email account response."""

    id: uuid.UUID
    imap_host: str
    imap_port: int
    imap_user: str
    folder: str
    polling_seconds: int
    enabled: bool
    last_poll_at: datetime | None
    created_at: datetime


class EmailStatusResponse(BaseModel):
    """Schema for email sync status."""

    account_id: uuid.UUID
    enabled: bool
    last_poll_at: datetime | None
    last_uid: int | None
    status: str


# Analytics schemas
class AnalyticsOverviewResponse(BaseModel):
    """Schema for analytics overview."""

    tickets_today: int
    tickets_week: int
    tickets_month: int
    auto_send_rate: float
    escalation_rate: float
    avg_first_response_seconds: float | None
    resolution_rate: float
    intent_distribution: dict[str, int]


# Error schemas
class ErrorResponse(BaseModel):
    """Schema for error responses."""

    detail: str
    code: str | None = None
    request_id: str | None = None


class ValidationErrorResponse(BaseModel):
    """Schema for validation error responses."""

    detail: list[dict[str, Any]]
    code: str = "validation_error"
    request_id: str | None = None
