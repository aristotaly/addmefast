from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from datetime import datetime

from shopassist.api import deps
from shopassist.db.session import get_db
from shopassist.db.models import Ticket, User, Store

router = APIRouter()

class TicketCreate(BaseModel):
    subject: str
    channel: str = "chat"
    message: str # Initial message content

class TicketResponse(BaseModel):
    id: int
    store_id: int
    subject: Optional[str]
    status: str
    created_at: datetime

@router.get("/", response_model=List[TicketResponse])
async def read_tickets(
    store_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Retrieve tickets for a store.
    """
    # Verify store ownership
    store_result = await db.execute(select(Store).where(Store.id == store_id, Store.owner_user_id == current_user.id))
    if not store_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Store not found")

    result = await db.execute(
        select(Ticket).where(Ticket.store_id == store_id).offset(skip).limit(limit)
    )
    return result.scalars().all()
