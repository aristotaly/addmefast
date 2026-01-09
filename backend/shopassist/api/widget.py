"""Widget API endpoints for chat functionality."""

import hashlib
import secrets
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from shopassist.api.deps import DbSession, get_store_by_key
from shopassist.api.schemas import (
    WidgetMessageRequest,
    WidgetMessageResponse,
    WidgetSessionCreate,
    WidgetSessionResponse,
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

router = APIRouter(prefix="/widget", tags=["widget"])


def hash_email(email: str) -> str:
    """Hash email for privacy."""
    return hashlib.sha256(email.lower().strip().encode()).hexdigest()


@router.post("/{store_key}/session", response_model=WidgetSessionResponse)
async def create_session(
    store_key: str,
    session_data: WidgetSessionCreate,
    db: DbSession,
) -> WidgetSessionResponse:
    """Create or resume a widget session."""
    # Get store by key
    result = await db.execute(select(Store).where(Store.store_key == store_key))
    store = result.scalar_one_or_none()

    if not store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Store not found",
        )

    # Generate or use provided session ID
    session_id = session_data.session_id or secrets.token_urlsafe(24)

    # Check for existing ticket with this session
    ticket_result = await db.execute(
        select(Ticket).where(
            Ticket.store_id == store.id,
            Ticket.session_id == session_id,
            Ticket.channel == TicketChannel.CHAT,
        )
    )
    ticket = ticket_result.scalar_one_or_none()

    return WidgetSessionResponse(
        session_id=session_id,
        ticket_id=ticket.id if ticket else None,
    )


@router.post("/{store_key}/message", response_model=WidgetMessageResponse)
async def send_message(
    store_key: str,
    message_data: WidgetMessageRequest,
    db: DbSession,
) -> WidgetMessageResponse:
    """Send a message from the widget and get AI response."""
    # Get store by key
    result = await db.execute(select(Store).where(Store.store_key == store_key))
    store = result.scalar_one_or_none()

    if not store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Store not found",
        )

    # Find or create customer
    customer = None
    if message_data.customer_email:
        email_hash = hash_email(message_data.customer_email)
        customer_result = await db.execute(
            select(Customer).where(
                Customer.store_id == store.id,
                Customer.email_hash == email_hash,
            )
        )
        customer = customer_result.scalar_one_or_none()

        if not customer:
            customer = Customer(
                store_id=store.id,
                email=message_data.customer_email,
                email_hash=email_hash,
            )
            db.add(customer)
            await db.flush()

    # Find or create ticket
    ticket_result = await db.execute(
        select(Ticket).where(
            Ticket.store_id == store.id,
            Ticket.session_id == message_data.session_id,
            Ticket.channel == TicketChannel.CHAT,
        )
    )
    ticket = ticket_result.scalar_one_or_none()

    if not ticket:
        ticket = Ticket(
            store_id=store.id,
            customer_id=customer.id if customer else None,
            channel=TicketChannel.CHAT,
            status=TicketStatus.OPEN,
            session_id=message_data.session_id,
            subject="Chat conversation",
        )
        db.add(ticket)
        await db.flush()
    elif customer and not ticket.customer_id:
        ticket.customer_id = customer.id

    # Save customer message
    customer_message = Message(
        ticket_id=ticket.id,
        sender_type=MessageSenderType.CUSTOMER,
        content=message_data.message,
        metadata_json={
            "order_number": message_data.order_number,
        } if message_data.order_number else None,
    )
    db.add(customer_message)
    await db.flush()

    # TODO: Run agent orchestrator here
    # For now, return a placeholder response
    # This will be implemented in Phase 4

    # Check if we need more information
    requires_info = None
    if not message_data.customer_email:
        # Check if message seems to need order lookup
        message_lower = message_data.message.lower()
        if any(keyword in message_lower for keyword in ["order", "tracking", "delivery", "return", "refund"]):
            requires_info = {
                "email": True,
                "order_number": True,
            }

    # Placeholder response
    response_content = (
        "Thank you for your message. Our support team will get back to you shortly. "
        "In the meantime, is there anything else I can help you with?"
    )

    if requires_info:
        response_content = (
            "I'd be happy to help you with that! To look up your order information, "
            "could you please provide your order number and the email address used for the order?"
        )

    # Save agent response
    agent_message = Message(
        ticket_id=ticket.id,
        sender_type=MessageSenderType.AGENT,
        content=response_content,
        metadata_json={
            "placeholder": True,  # Mark as placeholder until agent is implemented
        },
    )
    db.add(agent_message)

    ticket.status = TicketStatus.PENDING_CUSTOMER
    await db.commit()

    return WidgetMessageResponse(
        message=response_content,
        citations=[],
        actions=[],
        requires_info=requires_info,
    )


@router.get("/{store_key}/history/{session_id}")
async def get_chat_history(
    store_key: str,
    session_id: str,
    db: DbSession,
) -> list[dict]:
    """Get chat history for a session."""
    # Get store by key
    result = await db.execute(select(Store).where(Store.store_key == store_key))
    store = result.scalar_one_or_none()

    if not store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Store not found",
        )

    # Find ticket
    ticket_result = await db.execute(
        select(Ticket)
        .where(
            Ticket.store_id == store.id,
            Ticket.session_id == session_id,
            Ticket.channel == TicketChannel.CHAT,
        )
        .options(selectinload(Ticket.messages))
    )
    ticket = ticket_result.scalar_one_or_none()

    if not ticket:
        return []

    return [
        {
            "id": str(msg.id),
            "sender": msg.sender_type.value,
            "content": msg.content,
            "timestamp": msg.created_at.isoformat(),
        }
        for msg in ticket.messages
    ]
