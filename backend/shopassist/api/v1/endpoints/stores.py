from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import secrets

from shopassist.api import deps
from shopassist.db.session import get_db
from shopassist.db.models import Store, User

router = APIRouter()

class StoreCreate(BaseModel):
    name: str
    domain: str

class StoreResponse(BaseModel):
    id: int
    name: str
    domain: str
    store_key: str

@router.get("/", response_model=List[StoreResponse])
async def read_stores(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Retrieve stores.
    """
    result = await db.execute(
        select(Store).where(Store.owner_user_id == current_user.id).offset(skip).limit(limit)
    )
    return result.scalars().all()

@router.post("/", response_model=StoreResponse)
async def create_store(
    *,
    db: AsyncSession = Depends(get_db),
    store_in: StoreCreate,
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Create new store.
    """
    # Generate a random store key
    store_key = secrets.token_urlsafe(16)
    
    store = Store(
        name=store_in.name,
        domain=store_in.domain,
        owner_user_id=current_user.id,
        store_key=store_key
    )
    db.add(store)
    await db.commit()
    await db.refresh(store)
    return store
