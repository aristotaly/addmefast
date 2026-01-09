"""Add orders cache and return requests.

Revision ID: 0002_orders_returns
Revises: 0001_initial
Create Date: 2026-01-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "0002_orders_returns"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "orders_cache",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("store_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_id", sa.String(length=80), nullable=False),
        sa.Column("order_number", sa.String(length=80), nullable=False),
        sa.Column("customer_email_hash", sa.String(length=128), nullable=False),
        sa.Column("status_json", sa.JSON(), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=False), nullable=False),
        sa.ForeignKeyConstraint(["store_id"], ["stores.id"]),
        sa.UniqueConstraint("store_id", "order_id", name="uq_orders_cache_store_order_id"),
    )
    op.create_index("ix_orders_cache_store_id", "orders_cache", ["store_id"], unique=False)
    op.create_index("ix_orders_cache_order_number", "orders_cache", ["order_number"], unique=False)
    op.create_index("ix_orders_cache_customer_email_hash", "orders_cache", ["customer_email_hash"], unique=False)

    op.create_table(
        "return_requests",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("store_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ticket_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_id", sa.String(length=80), nullable=False),
        sa.Column("items_json", sa.JSON(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("eligibility_status", sa.String(length=50), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=False), nullable=False),
        sa.ForeignKeyConstraint(["store_id"], ["stores.id"]),
        sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"]),
    )
    op.create_index("ix_return_requests_store_id", "return_requests", ["store_id"], unique=False)
    op.create_index("ix_return_requests_ticket_id", "return_requests", ["ticket_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_return_requests_ticket_id", table_name="return_requests")
    op.drop_index("ix_return_requests_store_id", table_name="return_requests")
    op.drop_table("return_requests")

    op.drop_index("ix_orders_cache_customer_email_hash", table_name="orders_cache")
    op.drop_index("ix_orders_cache_order_number", table_name="orders_cache")
    op.drop_index("ix_orders_cache_store_id", table_name="orders_cache")
    op.drop_table("orders_cache")

