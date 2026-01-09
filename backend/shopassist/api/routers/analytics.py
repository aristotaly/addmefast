from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.core.auth import get_current_user
from shopassist.db.models import AgentRun, Store, Ticket, User
from shopassist.db.session import db_session

router = APIRouter()


async def _require_store_access(session: AsyncSession, *, store_id: uuid.UUID, user: User) -> None:
    store = (await session.execute(select(Store).where(Store.id == store_id))).scalar_one_or_none()
    if store is None or store.owner_user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")


@router.get("/stores/{store_id}/analytics/overview")
async def analytics_overview(
    store_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> dict:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    await _require_store_access(session, store_id=store_uuid, user=current_user)

    since = datetime.utcnow() - timedelta(days=7)

    tickets_total = (
        await session.execute(select(func.count()).select_from(Ticket).where(Ticket.store_id == store_uuid))
    ).scalar_one()
    tickets_week = (
        await session.execute(
            select(func.count()).select_from(Ticket).where(Ticket.store_id == store_uuid, Ticket.created_at >= since)
        )
    ).scalar_one()
    escalations_week = (
        await session.execute(
            select(func.count())
            .select_from(AgentRun)
            .where(AgentRun.store_id == store_uuid, AgentRun.created_at >= since, AgentRun.escalate.is_(True))
        )
    ).scalar_one()

    intents = (
        await session.execute(
            select(AgentRun.intent, func.count().label("count"))
            .where(AgentRun.store_id == store_uuid, AgentRun.created_at >= since)
            .group_by(AgentRun.intent)
            .order_by(func.count().desc())
        )
    ).all()

    return {
        "tickets_total": int(tickets_total),
        "tickets_last_7d": int(tickets_week),
        "escalations_last_7d": int(escalations_week),
        "top_intents_last_7d": [{"intent": i.intent, "count": int(i.count)} for i in intents],
    }

