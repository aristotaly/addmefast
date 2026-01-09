from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Integer, DateTime, Boolean, ForeignKey, Text, JSON, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
from shopassist.db.base import Base

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(String, default="admin") # admin, agent
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    stores: Mapped[List["Store"]] = relationship("Store", back_populates="owner")


class Store(Base):
    __tablename__ = "stores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    owner_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String)
    domain: Mapped[str] = mapped_column(String, nullable=True)
    store_key: Mapped[str] = mapped_column(String, unique=True, index=True) # For widget
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    owner: Mapped["User"] = relationship("User", back_populates="stores")
    shopify_integration: Mapped[Optional["StoreIntegrationShopify"]] = relationship("StoreIntegrationShopify", back_populates="store", uselist=False)
    knowledge_documents: Mapped[List["KnowledgeDocument"]] = relationship("KnowledgeDocument", back_populates="store")
    tickets: Mapped[List["Ticket"]] = relationship("Ticket", back_populates="store")
    email_account: Mapped[Optional["EmailAccount"]] = relationship("EmailAccount", back_populates="store", uselist=False)


class StoreIntegrationShopify(Base):
    __tablename__ = "store_integrations_shopify"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"), unique=True)
    shop_domain: Mapped[str] = mapped_column(String)
    access_token_encrypted: Mapped[str] = mapped_column(String)
    scope: Mapped[str] = mapped_column(String)
    installed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    store: Mapped["Store"] = relationship("Store", back_populates="shopify_integration")


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"))
    email: Mapped[str] = mapped_column(String, index=True)
    name: Mapped[Optional[str]] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    tickets: Mapped[List["Ticket"]] = relationship("Ticket", back_populates="customer")


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"))
    customer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("customers.id"))
    channel: Mapped[str] = mapped_column(String) # chat, email
    status: Mapped[str] = mapped_column(String, default="open") # open, pending_customer, pending_agent, resolved, escalated
    priority: Mapped[str] = mapped_column(String, default="normal")
    subject: Mapped[Optional[str]] = mapped_column(String)
    assigned_to: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    risk_flag: Mapped[bool] = mapped_column(Boolean, default=False)
    risk_reason: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    store: Mapped["Store"] = relationship("Store", back_populates="tickets")
    customer: Mapped[Optional["Customer"]] = relationship("Customer", back_populates="tickets")
    messages: Mapped[List["Message"]] = relationship("Message", back_populates="ticket")
    agent_runs: Mapped[List["AgentRun"]] = relationship("AgentRun", back_populates="ticket")
    return_requests: Mapped[List["ReturnRequest"]] = relationship("ReturnRequest", back_populates="ticket")


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"))
    sender_type: Mapped[str] = mapped_column(String) # customer, agent, admin, system
    content: Mapped[str] = mapped_column(Text)
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    ticket: Mapped["Ticket"] = relationship("Ticket", back_populates="messages")


class OrdersCache(Base):
    __tablename__ = "orders_cache"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"))
    order_id: Mapped[str] = mapped_column(String) # Shopify Order ID
    order_number: Mapped[str] = mapped_column(String)
    customer_email_hash: Mapped[str] = mapped_column(String)
    status_json: Mapped[dict] = mapped_column(JSON)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ReturnRequest(Base):
    __tablename__ = "return_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"))
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"))
    order_id: Mapped[str] = mapped_column(String)
    items_json: Mapped[dict] = mapped_column(JSON)
    reason: Mapped[str] = mapped_column(String)
    eligibility_status: Mapped[str] = mapped_column(String) # eligible, not_eligible, manual_review
    instructions: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    ticket: Mapped["Ticket"] = relationship("Ticket", back_populates="return_requests")


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"))
    source_type: Mapped[str] = mapped_column(String) # product, policy, faq, manual
    source_id: Mapped[Optional[str]] = mapped_column(String) # e.g. shopify product id
    title: Mapped[str] = mapped_column(String)
    content: Mapped[str] = mapped_column(Text)
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    store: Mapped["Store"] = relationship("Store", back_populates="knowledge_documents")
    chunks: Mapped[List["KnowledgeChunk"]] = relationship("KnowledgeChunk", back_populates="document", cascade="all, delete-orphan")


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"), index=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("knowledge_documents.id"))
    chunk_index: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)
    embedding = mapped_column(Vector(384)) # 384 for all-MiniLM-L6-v2 (sentence-transformers default)
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON)

    document: Mapped["KnowledgeDocument"] = relationship("KnowledgeDocument", back_populates="chunks")


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"))
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"))
    model_name: Mapped[str] = mapped_column(String)
    intent: Mapped[str] = mapped_column(String)
    confidence: Mapped[float] = mapped_column(Float) # scaled or just float? float is better.
    escalate: Mapped[bool] = mapped_column(Boolean)
    safety_decision_json: Mapped[dict] = mapped_column(JSON)
    retrieved_chunks_json: Mapped[dict] = mapped_column(JSON)
    tool_calls_json: Mapped[dict] = mapped_column(JSON)
    output_json: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    ticket: Mapped["Ticket"] = relationship("Ticket", back_populates="agent_runs")


class EmailAccount(Base):
    __tablename__ = "email_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"), unique=True)
    imap_host: Mapped[str] = mapped_column(String)
    imap_user: Mapped[str] = mapped_column(String)
    imap_password_encrypted: Mapped[str] = mapped_column(String)
    folder: Mapped[str] = mapped_column(String, default="INBOX")
    polling_seconds: Mapped[int] = mapped_column(Integer, default=60)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    last_uid: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    store: Mapped["Store"] = relationship("Store", back_populates="email_account")


class OutboundEmail(Base):
    __tablename__ = "outbound_emails"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"))
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"))
    to_email: Mapped[str] = mapped_column(String)
    subject: Mapped[str] = mapped_column(String)
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String, default="draft") # draft, sent, failed
    provider_meta_json: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
