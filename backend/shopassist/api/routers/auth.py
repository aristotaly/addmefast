from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.api.schemas import LoginRequest, RegisterRequest, TokenResponse, UserPublic
from shopassist.core.auth import create_access_token, hash_password, verify_password
from shopassist.db.models import User
from shopassist.db.session import db_session

router = APIRouter()


@router.post("/register", response_model=UserPublic)
async def register(req: RegisterRequest, session: AsyncSession = Depends(db_session)) -> UserPublic:
    exists = await session.execute(select(User).where(User.email == req.email))
    if exists.scalar_one_or_none() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    user = User(email=req.email, password_hash=hash_password(req.password))
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return UserPublic.model_validate(user, from_attributes=True)


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, session: AsyncSession = Depends(db_session)) -> TokenResponse:
    result = await session.execute(select(User).where(User.email == req.email))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token = create_access_token(sub=str(user.id), extra={"role": user.role.value})
    return TokenResponse(access_token=token)

