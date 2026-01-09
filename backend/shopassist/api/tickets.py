"""Ticket management API endpoints."""

import hashlib
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from shopassist.api.deps import CurrentUser, DbSession, get_store
from shopassist.api.schemas import (
    MessageCreate,
    MessageResponse,
    TicketCreate,
    TicketDetailResponse,
    TicketListResponse,
    TicketResponse,
    TicketUpdate,
)
from shopassist.db.models import (
    Customer,
    Message,
    MessageSenderType,
    Store,
    Ticket,
    TicketChannel,
    TicketStatus,
)

router = APIRouter(tags=["tickets"])


def hash_email(email: str) -> str:
    """Hash email for privacy."""
    return hashlib.sha256(email.lower().strip().encode()).hexdigest()


@router.get("/stores/{store_id}/tickets", response_model=TicketListResponse)
async def list_tickets(
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: TicketStatus | None = None,
    channel: TicketChannel | None = None,
    search: str | None = None,
) -> TicketListResponse:
    """List tickets for a store with filtering and pagination."""
    query = (
        select(Ticket)
        .where(Ticket.store_id == store.id)
        .options(selectinload(Ticket.customer))
    )

    # Apply filters
    if status:
        query = query.where(Ticket.status == status)
    if channel:
        query = query.where(Ticket.channel == channel)
    if search:
        query = query.where(
            or_(
                Ticket.subject.ilike(f"%{search}%"),
                Ticket.id.cast(str).ilike(f"%{search}%"),
            )
        )

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    # Apply pagination
    query = query.order_by(Ticket.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    tickets = list(result.scalars().all())

    return TicketListResponse(
        items=tickets,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/stores/{store_id}/tickets", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def create_ticket(
    ticket_data: TicketCreate,
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> Ticket:
    """Create a new ticket manually."""
    customer = None

    # Create or find customer if email provided
    if ticket_data.customer_email:
        email_hash = hash_email(ticket_data.customer_email)
        result = await db.execute(
            select(Customer).where(
                Customer.store_id == store.id,
                Customer.email_hash == email_hash,
            )
        )
        customer = result.scalar_one_or_none()

        if not customer:
            customer = Customer(
                store_id=store.id,
                email=ticket_data.customer_email,
                email_hash=email_hash,
                name=ticket_data.customer_name,
            )
            db.add(customer)
            await db.flush()

    # Create ticket
    ticket = Ticket(
        store_id=store.id,
        customer_id=customer.id if customer else None,
        channel=ticket_data.channel,
        subject=ticket_data.subject,
        status=TicketStatus.OPEN,
    )
    db.add(ticket)
    await db.flush()

    # Add initial message if provided
    if ticket_data.initial_message:
        message = Message(
            ticket_id=ticket.id,
            sender_type=MessageSenderType.CUSTOMER,
            content=ticket_data.initial_message,
        )
        db.add(message)

    await db.commit()
    await db.refresh(ticket)

    return ticket


@router.get("/tickets/{ticket_id}", response_model=TicketDetailResponse)
async def get_ticket(
    ticket_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
) -> Ticket:
    """Get ticket details with messages and agent runs."""
    result = await db.execute(
        select(Ticket)
        .where(Ticket.id == ticket_id)
        .options(
            selectinload(Ticket.customer),
            selectinload(Ticket.messages),
            selectinload(Ticket.agent_runs),
        )
    )
    ticket = result.scalar_one_or_none()

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    # Check access
    store_result = await db.execute(
        select(Store).where(Store.id == ticket.store_id)
    )
    store = store_result.scalar_one_or_none()

    if not store or store.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this ticket",
        )

    return ticket


@router.patch("/tickets/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: uuid.UUID,
    ticket_data: TicketUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> Ticket:
    """Update ticket status, priority, or assignment."""
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    # Check access
    store_result = await db.execute(
        select(Store).where(Store.id == ticket.store_id)
    )
    store = store_result.scalar_one_or_none()

    if not store or store.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this ticket",
        )

    # Update fields
    if ticket_data.status is not None:
        ticket.status = ticket_data.status
        if ticket_data.status == TicketStatus.RESOLVED:
            from datetime import datetime, timezone
            ticket.resolved_at = datetime.now(timezone.utc)
    if ticket_data.priority is not None:
        ticket.priority = ticket_data.priority
    if ticket_data.assigned_to is not None:
        ticket.assigned_to = ticket_data.assigned_to
    if ticket_data.risk_flag is not None:
        ticket.risk_flag = ticket_data.risk_flag
    if ticket_data.risk_reason is not None:
        ticket.risk_reason = ticket_data.risk_reason

    await db.commit()
    await db.refresh(ticket)

    return ticket


@router.post("/tickets/{ticket_id}/messages", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def add_message(
    ticket_id: uuid.UUID,
    message_data: MessageCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> Message:
    """Add a message to a ticket (admin response)."""
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    # Check access
    store_result = await db.execute(
        select(Store).where(Store.id == ticket.store_id)
    )
    store = store_result.scalar_one_or_none()

    if not store or store.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this ticket",
        )

    message = Message(
        ticket_id=ticket.id,
        sender_type=message_data.sender_type,
        content=message_data.content,
    )
    db.add(message)

    # Update ticket status
    if message_data.sender_type == MessageSenderType.ADMIN:
        ticket.status = TicketStatus.PENDING_CUSTOMER

    await db.commit()
    await db.refresh(message)

    return message
