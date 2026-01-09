from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.api.schemas import (
    MessageCreateRequest,
    MessagePublic,
    TicketCreateRequest,
    TicketDetail,
    TicketPublic,
)
from shopassist.core.auth import get_current_user
from shopassist.db.models import Customer, Message, SenderType, Store, Ticket, TicketChannel, User
from shopassist.db.session import db_session

router = APIRouter()


async def _require_store_access(session: AsyncSession, *, store_id: uuid.UUID, user: User) -> Store:
    result = await session.execute(select(Store).where(Store.id == store_id))
    store = result.scalar_one_or_none()
    if store is None or store.owner_user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    return store


@router.get("/stores/{store_id}/tickets", response_model=list[TicketPublic])
async def list_tickets(
    store_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> list[TicketPublic]:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    await _require_store_access(session, store_id=store_uuid, user=current_user)

    result = await session.execute(select(Ticket).where(Ticket.store_id == store_uuid).order_by(Ticket.updated_at.desc()))
    tickets = result.scalars().all()
    return [TicketPublic.model_validate(t, from_attributes=True) for t in tickets]


@router.post("/stores/{store_id}/tickets", response_model=TicketPublic)
async def create_ticket(
    store_id: str,
    req: TicketCreateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> TicketPublic:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    await _require_store_access(session, store_id=store_uuid, user=current_user)

    customer_id: uuid.UUID | None = None
    if req.customer_email:
        result = await session.execute(
            select(Customer).where(Customer.store_id == store_uuid, Customer.email == req.customer_email)
        )
        customer = result.scalar_one_or_none()
        if customer is None:
            customer = Customer(store_id=store_uuid, email=req.customer_email, name=req.customer_name)
            session.add(customer)
            await session.flush()
        customer_id = customer.id

    ticket = Ticket(
        store_id=store_uuid,
        customer_id=customer_id,
        channel=TicketChannel(req.channel),
        subject=req.subject,
        updated_at=datetime.utcnow(),
    )
    session.add(ticket)
    await session.flush()

    if req.initial_message:
        msg = Message(
            ticket_id=ticket.id,
            sender_type=SenderType.customer,
            content=req.initial_message,
            metadata_json={},
        )
        session.add(msg)
        ticket.updated_at = datetime.utcnow()

    await session.commit()
    await session.refresh(ticket)
    return TicketPublic.model_validate(ticket, from_attributes=True)


@router.get("/tickets/{ticket_id}", response_model=TicketDetail)
async def get_ticket(
    ticket_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> TicketDetail:
    try:
        ticket_uuid = uuid.UUID(ticket_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    result = await session.execute(select(Ticket).where(Ticket.id == ticket_uuid))
    ticket = result.scalar_one_or_none()
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    await _require_store_access(session, store_id=ticket.store_id, user=current_user)

    msgs = await session.execute(select(Message).where(Message.ticket_id == ticket_uuid).order_by(Message.created_at.asc()))
    messages = msgs.scalars().all()

    return TicketDetail(
        ticket=TicketPublic.model_validate(ticket, from_attributes=True),
        messages=[MessagePublic.model_validate(m, from_attributes=True) for m in messages],
    )


@router.post("/tickets/{ticket_id}/messages", response_model=MessagePublic)
async def add_message(
    ticket_id: str,
    req: MessageCreateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> MessagePublic:
    try:
        ticket_uuid = uuid.UUID(ticket_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    result = await session.execute(select(Ticket).where(Ticket.id == ticket_uuid))
    ticket = result.scalar_one_or_none()
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    await _require_store_access(session, store_id=ticket.store_id, user=current_user)

    msg = Message(
        ticket_id=ticket_uuid,
        sender_type=SenderType(req.sender_type),
        content=req.content,
        metadata_json=req.metadata_json,
    )
    session.add(msg)
    ticket.updated_at = datetime.utcnow()
    await session.commit()
    await session.refresh(msg)
    return MessagePublic.model_validate(msg, from_attributes=True)

