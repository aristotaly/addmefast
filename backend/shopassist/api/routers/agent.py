from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.api.schemas import AgentRunRequest, AgentRunResponse
from shopassist.core.auth import get_current_user
from shopassist.db.models import Store, Ticket, User
from shopassist.db.session import db_session
from shopassist.tickets.agent_orchestrator import run_agent_for_ticket

router = APIRouter()


async def _require_ticket_access(session: AsyncSession, *, ticket: Ticket, user: User) -> None:
    store = (await session.execute(select(Store).where(Store.id == ticket.store_id))).scalar_one_or_none()
    if store is None or store.owner_user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")


@router.post("/tickets/{ticket_id}/agent/run", response_model=AgentRunResponse)
async def agent_run(
    ticket_id: str,
    req: AgentRunRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> AgentRunResponse:
    try:
        tid = uuid.UUID(ticket_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    ticket = (await session.execute(select(Ticket).where(Ticket.id == tid))).scalar_one_or_none()
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    await _require_ticket_access(session, ticket=ticket, user=current_user)

    result = await run_agent_for_ticket(session, ticket_id=tid, customer_message=req.customer_message)
    out = result.output
    return AgentRunResponse(
        customer_message=out.customer_message,
        internal_notes=out.internal_notes,
        actions_taken=out.actions_taken,
        citations=[c.model_dump() for c in out.citations],
        confidence=out.confidence,
        escalate=out.escalate,
        escalate_reason=out.escalate_reason,
        safety=result.safety.__dict__,
    )

