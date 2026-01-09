from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.api.schemas import ReturnsEvaluateRequest, ReturnsEvaluateResponse
from shopassist.core.auth import get_current_user
from shopassist.db.models import ReturnRequest, Store, Ticket, User
from shopassist.db.session import db_session
from shopassist.integrations.shopify.order_lookup import lookup_order_status
from shopassist.tickets.returns_workflow import evaluate_return_eligibility

router = APIRouter()


async def _require_ticket_access(session: AsyncSession, *, ticket: Ticket, user: User) -> None:
    store = (await session.execute(select(Store).where(Store.id == ticket.store_id))).scalar_one_or_none()
    if store is None or store.owner_user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")


@router.post("/tickets/{ticket_id}/returns/evaluate", response_model=ReturnsEvaluateResponse)
async def evaluate_returns(
    ticket_id: str,
    req: ReturnsEvaluateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> ReturnsEvaluateResponse:
    try:
        tid = uuid.UUID(ticket_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    ticket = (await session.execute(select(Ticket).where(Ticket.id == tid))).scalar_one_or_none()
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    await _require_ticket_access(session, ticket=ticket, user=current_user)

    order_status = await lookup_order_status(
        session,
        store_id=ticket.store_id,
        order_number=req.order_number,
        customer_email=str(req.customer_email),
    )
    eligible, status_code, instructions = evaluate_return_eligibility(
        order_status=order_status,
        items=req.items,
        reason=req.reason,
    )
    return ReturnsEvaluateResponse(
        eligible=eligible,
        eligibility_status=status_code,
        instructions=instructions,
        citations=[],
    )


@router.post("/tickets/{ticket_id}/returns/create")
async def create_return(
    ticket_id: str,
    req: ReturnsEvaluateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> dict:
    try:
        tid = uuid.UUID(ticket_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    ticket = (await session.execute(select(Ticket).where(Ticket.id == tid))).scalar_one_or_none()
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    await _require_ticket_access(session, ticket=ticket, user=current_user)

    order_status = await lookup_order_status(
        session,
        store_id=ticket.store_id,
        order_number=req.order_number,
        customer_email=str(req.customer_email),
    )
    eligible, status_code, instructions = evaluate_return_eligibility(
        order_status=order_status,
        items=req.items,
        reason=req.reason,
    )

    if not order_status:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order not found")

    rr = ReturnRequest(
        store_id=ticket.store_id,
        ticket_id=ticket.id,
        order_id=str(order_status.get("order_id")),
        items_json={"items": req.items},
        reason=req.reason,
        eligibility_status=status_code,
        instructions=instructions,
    )
    session.add(rr)
    await session.commit()
    return {"status": "created", "return_request_id": str(rr.id), "eligible": eligible}

