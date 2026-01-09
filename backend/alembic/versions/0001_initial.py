"""Initial schema.

Revision ID: 0001_initial
Revises: 
Create Date: 2026-01-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector


revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "users",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.Enum("owner", "admin", "agent", name="userrole"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=False), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "stores",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("owner_user_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("domain", sa.String(length=255), nullable=True),
        sa.Column("store_key", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=False), nullable=False),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"]),
    )
    op.create_index("ix_stores_store_key", "stores", ["store_key"], unique=True)

    op.create_table(
        "store_settings",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("store_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("auto_send_enabled", sa.Boolean(), nullable=False),
        sa.Column("min_confidence_autosend", sa.Float(), nullable=False),
        sa.Column("min_similarity_threshold", sa.Float(), nullable=False),
        sa.Column("refund_sensitive_mode", sa.Boolean(), nullable=False),
        sa.Column("escalation_keywords", sa.JSON(), nullable=False),
        sa.Column("always_escalate_intents", sa.JSON(), nullable=False),
        sa.Column("retention_days", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["store_id"], ["stores.id"]),
        sa.UniqueConstraint("store_id", name="uq_store_settings_store_id"),
    )

    op.create_table(
        "store_integration_shopify",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("store_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("shop_domain", sa.String(length=255), nullable=False),
        sa.Column("access_token_encrypted", sa.Text(), nullable=False),
        sa.Column("scope", sa.String(length=500), nullable=True),
        sa.Column("installed_at", sa.DateTime(timezone=False), nullable=False),
        sa.Column("last_sync_at", sa.DateTime(timezone=False), nullable=True),
        sa.ForeignKeyConstraint(["store_id"], ["stores.id"]),
        sa.UniqueConstraint("store_id", name="uq_shopify_store_id"),
    )

    op.create_table(
        "customers",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("store_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=False), nullable=False),
        sa.ForeignKeyConstraint(["store_id"], ["stores.id"]),
        sa.UniqueConstraint("store_id", "email", name="uq_customers_store_email"),
    )
    op.create_index("ix_customers_store_id", "customers", ["store_id"], unique=False)

    op.create_table(
        "tickets",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("store_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("customer_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("channel", sa.Enum("chat", "email", name="ticketchannel"), nullable=False),
        sa.Column("status", sa.Enum("open", "pending_customer", "pending_agent", "resolved", "escalated", name="ticketstatus"), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("subject", sa.String(length=300), nullable=True),
        sa.Column("assigned_to", sa.dialects.postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("risk_flag", sa.Boolean(), nullable=False),
        sa.Column("risk_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=False), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=False), nullable=False),
        sa.ForeignKeyConstraint(["store_id"], ["stores.id"]),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"]),
        sa.ForeignKeyConstraint(["assigned_to"], ["users.id"]),
    )
    op.create_index("ix_tickets_store_id", "tickets", ["store_id"], unique=False)
    op.create_index("ix_tickets_store_status", "tickets", ["store_id", "status"], unique=False)

    op.create_table(
        "messages",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("ticket_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sender_type", sa.Enum("customer", "agent", "admin", "system", name="sendertype"), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=False), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"]),
    )
    op.create_index("ix_messages_ticket_id", "messages", ["ticket_id"], unique=False)

    op.create_table(
        "knowledge_documents",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("store_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_type", sa.String(length=50), nullable=False),
        sa.Column("source_id", sa.String(length=200), nullable=True),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=False), nullable=False),
        sa.ForeignKeyConstraint(["store_id"], ["stores.id"]),
    )
    op.create_index("ix_knowledge_documents_store_id", "knowledge_documents", ["store_id"], unique=False)

    op.create_table(
        "knowledge_chunks",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("store_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("search_tsv", sa.dialects.postgresql.TSVECTOR(), nullable=True),
        sa.Column("embedding", Vector(384), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["store_id"], ["stores.id"]),
        sa.ForeignKeyConstraint(["document_id"], ["knowledge_documents.id"]),
        sa.UniqueConstraint("document_id", "chunk_index", name="uq_chunk_doc_index"),
    )
    op.create_index("ix_knowledge_chunks_store_id", "knowledge_chunks", ["store_id"], unique=False)
    op.create_index("ix_knowledge_chunks_document_id", "knowledge_chunks", ["document_id"], unique=False)
    op.execute("CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_search_tsv ON knowledge_chunks USING gin (search_tsv)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_embedding ON knowledge_chunks USING ivfflat (embedding vector_cosine_ops)")

    op.create_table(
        "agent_runs",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("store_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ticket_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("model_name", sa.String(length=200), nullable=False),
        sa.Column("intent", sa.String(length=50), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("escalate", sa.Boolean(), nullable=False),
        sa.Column("safety_decision_json", sa.JSON(), nullable=False),
        sa.Column("retrieved_chunks_json", sa.JSON(), nullable=False),
        sa.Column("tool_calls_json", sa.JSON(), nullable=False),
        sa.Column("output_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=False), nullable=False),
        sa.ForeignKeyConstraint(["store_id"], ["stores.id"]),
        sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"]),
    )
    op.create_index("ix_agent_runs_store_id", "agent_runs", ["store_id"], unique=False)
    op.create_index("ix_agent_runs_ticket_id", "agent_runs", ["ticket_id"], unique=False)

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("store_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("actor_user_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(length=200), nullable=False),
        sa.Column("meta_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=False), nullable=False),
        sa.ForeignKeyConstraint(["store_id"], ["stores.id"]),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"]),
    )
    op.create_index("ix_audit_logs_store_id", "audit_logs", ["store_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_audit_logs_store_id", table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index("ix_agent_runs_ticket_id", table_name="agent_runs")
    op.drop_index("ix_agent_runs_store_id", table_name="agent_runs")
    op.drop_table("agent_runs")

    op.drop_index("ix_knowledge_chunks_document_id", table_name="knowledge_chunks")
    op.drop_index("ix_knowledge_chunks_store_id", table_name="knowledge_chunks")
    op.drop_table("knowledge_chunks")

    op.drop_index("ix_knowledge_documents_store_id", table_name="knowledge_documents")
    op.drop_table("knowledge_documents")

    op.drop_index("ix_messages_ticket_id", table_name="messages")
    op.drop_table("messages")

    op.drop_index("ix_tickets_store_status", table_name="tickets")
    op.drop_index("ix_tickets_store_id", table_name="tickets")
    op.drop_table("tickets")

    op.drop_index("ix_customers_store_id", table_name="customers")
    op.drop_table("customers")

    op.drop_table("store_integration_shopify")
    op.drop_table("store_settings")

    op.drop_index("ix_stores_store_key", table_name="stores")
    op.drop_table("stores")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")

    op.execute("DROP TYPE IF EXISTS sendertype")
    op.execute("DROP TYPE IF EXISTS ticketstatus")
    op.execute("DROP TYPE IF EXISTS ticketchannel")
    op.execute("DROP TYPE IF EXISTS userrole")

