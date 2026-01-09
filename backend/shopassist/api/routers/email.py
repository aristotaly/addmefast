from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.api.schemas import EmailAccountCreateRequest, EmailStatusResponse
from shopassist.core.auth import get_current_user
from shopassist.db.models import AuditLog, EmailAccount, Store, User
from shopassist.db.session import db_session
from shopassist.security.crypto import encrypt_str
from shopassist.workers.tasks import email_poll_account_task

router = APIRouter()


async def _require_store_access(session: AsyncSession, *, store_id: uuid.UUID, user: User) -> None:
    store = (await session.execute(select(Store).where(Store.id == store_id))).scalar_one_or_none()
    if store is None or store.owner_user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")


@router.post("/stores/{store_id}/email_accounts")
async def create_email_account(
    store_id: str,
    req: EmailAccountCreateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> dict[str, str]:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    await _require_store_access(session, store_id=store_uuid, user=current_user)

    acct = EmailAccount(
        store_id=store_uuid,
        imap_host=req.imap_host,
        imap_user=str(req.imap_user),
        imap_password_encrypted=encrypt_str(req.imap_password),
        folder=req.folder,
        polling_seconds=req.polling_seconds,
        enabled=req.enabled,
        last_uid=0,
    )
    session.add(acct)
    session.add(
        AuditLog(
            store_id=store_uuid,
            actor_user_id=current_user.id,
            action="email_accounts.create",
            meta_json={"imap_host": req.imap_host, "imap_user": str(req.imap_user), "folder": req.folder},
        )
    )
    await session.commit()
    return {"status": "created"}


@router.get("/stores/{store_id}/email/status", response_model=EmailStatusResponse)
async def email_status(
    store_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> EmailStatusResponse:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    await _require_store_access(session, store_id=store_uuid, user=current_user)

    acct = (
        await session.execute(select(EmailAccount).where(EmailAccount.store_id == store_uuid).order_by(EmailAccount.created_at.desc()))
    ).scalar_one_or_none()
    if acct is None:
        return EmailStatusResponse(configured=False)
    return EmailStatusResponse(configured=True, enabled=acct.enabled, last_uid=acct.last_uid)


@router.post("/stores/{store_id}/email/sync_now")
async def email_sync_now(
    store_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> dict:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    await _require_store_access(session, store_id=store_uuid, user=current_user)

    acct = (
        await session.execute(select(EmailAccount).where(EmailAccount.store_id == store_uuid).order_by(EmailAccount.created_at.desc()))
    ).scalar_one_or_none()
    if acct is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No email account configured")

    # MVP: enqueue poll task
    async_result = email_poll_account_task.delay(str(acct.id))
    return {"status": "enqueued", "task_id": async_result.id, "account_id": str(acct.id)}

