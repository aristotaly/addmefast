"""Add email accounts and outbound emails.

Revision ID: 0003_email_accounts_outbound
Revises: 0002_orders_returns
Create Date: 2026-01-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "0003_email_accounts_outbound"
down_revision = "0002_orders_returns"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "email_accounts",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("store_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("imap_host", sa.String(length=255), nullable=False),
        sa.Column("imap_user", sa.String(length=320), nullable=False),
        sa.Column("imap_password_encrypted", sa.Text(), nullable=False),
        sa.Column("folder", sa.String(length=100), nullable=False),
        sa.Column("polling_seconds", sa.Integer(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("last_uid", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=False), nullable=False),
        sa.ForeignKeyConstraint(["store_id"], ["stores.id"]),
    )
    op.create_index("ix_email_accounts_store_id", "email_accounts", ["store_id"], unique=False)

    op.create_table(
        "outbound_emails",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("store_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ticket_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("to_email", sa.String(length=320), nullable=False),
        sa.Column("subject", sa.String(length=300), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("provider_meta_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=False), nullable=False),
        sa.ForeignKeyConstraint(["store_id"], ["stores.id"]),
        sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"]),
    )
    op.create_index("ix_outbound_emails_store_id", "outbound_emails", ["store_id"], unique=False)
    op.create_index("ix_outbound_emails_ticket_id", "outbound_emails", ["ticket_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_outbound_emails_ticket_id", table_name="outbound_emails")
    op.drop_index("ix_outbound_emails_store_id", table_name="outbound_emails")
    op.drop_table("outbound_emails")

    op.drop_index("ix_email_accounts_store_id", table_name="email_accounts")
    op.drop_table("email_accounts")

