"""Analytics API endpoints."""

from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.api.deps import DbSession, get_store
from shopassist.api.schemas import AnalyticsOverviewResponse
from shopassist.db.models import AgentRun, Message, MessageSenderType, Store, Ticket, TicketStatus

router = APIRouter(tags=["analytics"])


@router.get("/stores/{store_id}/analytics/overview", response_model=AnalyticsOverviewResponse)
async def get_analytics_overview(
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> AnalyticsOverviewResponse:
    """Get analytics overview for a store."""
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=7)
    month_start = today_start - timedelta(days=30)

    # Tickets count by period
    tickets_today = await db.scalar(
        select(func.count())
        .select_from(Ticket)
        .where(Ticket.store_id == store.id, Ticket.created_at >= today_start)
    ) or 0

    tickets_week = await db.scalar(
        select(func.count())
        .select_from(Ticket)
        .where(Ticket.store_id == store.id, Ticket.created_at >= week_start)
    ) or 0

    tickets_month = await db.scalar(
        select(func.count())
        .select_from(Ticket)
        .where(Ticket.store_id == store.id, Ticket.created_at >= month_start)
    ) or 0

    # Auto-send rate (based on agent runs in past 30 days)
    total_runs = await db.scalar(
        select(func.count())
        .select_from(AgentRun)
        .where(AgentRun.store_id == store.id, AgentRun.created_at >= month_start)
    ) or 0

    auto_sent = await db.scalar(
        select(func.count())
        .select_from(AgentRun)
        .where(
            AgentRun.store_id == store.id,
            AgentRun.created_at >= month_start,
            AgentRun.safety_decision_json["allow_auto_send"].astext == "true",
        )
    ) or 0

    auto_send_rate = (auto_sent / total_runs * 100) if total_runs > 0 else 0.0

    # Escalation rate
    escalated = await db.scalar(
        select(func.count())
        .select_from(AgentRun)
        .where(
            AgentRun.store_id == store.id,
            AgentRun.created_at >= month_start,
            AgentRun.escalate == True,
        )
    ) or 0

    escalation_rate = (escalated / total_runs * 100) if total_runs > 0 else 0.0

    # Resolution rate
    total_tickets = await db.scalar(
        select(func.count())
        .select_from(Ticket)
        .where(Ticket.store_id == store.id, Ticket.created_at >= month_start)
    ) or 0

    resolved_tickets = await db.scalar(
        select(func.count())
        .select_from(Ticket)
        .where(
            Ticket.store_id == store.id,
            Ticket.created_at >= month_start,
            Ticket.status == TicketStatus.RESOLVED,
        )
    ) or 0

    resolution_rate = (resolved_tickets / total_tickets * 100) if total_tickets > 0 else 0.0

    # Average first response time (simplified - time between ticket creation and first agent message)
    # This is a complex query, simplified for now
    avg_first_response_seconds = None

    # Intent distribution
    intent_result = await db.execute(
        select(AgentRun.intent, func.count().label("count"))
        .where(
            AgentRun.store_id == store.id,
            AgentRun.created_at >= month_start,
            AgentRun.intent.isnot(None),
        )
        .group_by(AgentRun.intent)
    )
    intent_distribution = {row.intent: row.count for row in intent_result}

    return AnalyticsOverviewResponse(
        tickets_today=tickets_today,
        tickets_week=tickets_week,
        tickets_month=tickets_month,
        auto_send_rate=auto_send_rate,
        escalation_rate=escalation_rate,
        avg_first_response_seconds=avg_first_response_seconds,
        resolution_rate=resolution_rate,
        intent_distribution=intent_distribution,
    )
