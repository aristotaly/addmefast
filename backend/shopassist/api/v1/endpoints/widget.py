from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from shopassist.db.session import get_db
from shopassist.db.models import Store

router = APIRouter()

class SessionStart(BaseModel):
    store_key: str

@router.post("/session")
async def start_session(
    data: SessionStart,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Start a chat session for the widget.
    """
    result = await db.execute(select(Store).where(Store.store_key == data.store_key))
    store = result.scalar_one_or_none()
    if not store:
        raise HTTPException(status_code=404, detail="Invalid store key")
    
    return {"status": "ok", "store_name": store.name}
