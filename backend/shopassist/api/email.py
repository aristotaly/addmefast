"""Email configuration API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.api.deps import CurrentUser, DbSession, get_store
from shopassist.api.schemas import EmailAccountCreate, EmailAccountResponse, EmailStatusResponse
from shopassist.core.encryption import encrypt_value
from shopassist.db.models import EmailAccount, Store

router = APIRouter(tags=["email"])


@router.post("/stores/{store_id}/email_accounts", response_model=EmailAccountResponse, status_code=status.HTTP_201_CREATED)
async def create_email_account(
    account_data: EmailAccountCreate,
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> EmailAccount:
    """Create or update email account configuration."""
    # Check for existing account
    result = await db.execute(
        select(EmailAccount).where(EmailAccount.store_id == store.id)
    )
    existing = result.scalar_one_or_none()

    # Encrypt passwords
    imap_password = encrypt_value(account_data.imap_password)
    smtp_password = encrypt_value(account_data.smtp_password) if account_data.smtp_password else None

    if existing:
        # Update existing
        existing.imap_host = account_data.imap_host
        existing.imap_port = account_data.imap_port
        existing.imap_user = account_data.imap_user
        existing.imap_password_encrypted = imap_password
        existing.smtp_host = account_data.smtp_host
        existing.smtp_port = account_data.smtp_port
        existing.smtp_user = account_data.smtp_user
        existing.smtp_password_encrypted = smtp_password
        existing.folder = account_data.folder
        existing.polling_seconds = account_data.polling_seconds
        existing.enabled = True

        await db.commit()
        await db.refresh(existing)
        return existing

    else:
        # Create new
        account = EmailAccount(
            store_id=store.id,
            imap_host=account_data.imap_host,
            imap_port=account_data.imap_port,
            imap_user=account_data.imap_user,
            imap_password_encrypted=imap_password,
            smtp_host=account_data.smtp_host,
            smtp_port=account_data.smtp_port,
            smtp_user=account_data.smtp_user,
            smtp_password_encrypted=smtp_password,
            folder=account_data.folder,
            polling_seconds=account_data.polling_seconds,
            enabled=True,
        )
        db.add(account)
        await db.commit()
        await db.refresh(account)

        return account


@router.get("/stores/{store_id}/email/status", response_model=EmailStatusResponse)
async def get_email_status(
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> EmailStatusResponse:
    """Get email polling status."""
    result = await db.execute(
        select(EmailAccount).where(EmailAccount.store_id == store.id)
    )
    account = result.scalar_one_or_none()

    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No email account configured",
        )

    return EmailStatusResponse(
        account_id=account.id,
        enabled=account.enabled,
        last_poll_at=account.last_poll_at,
        last_uid=account.last_uid,
        status="active" if account.enabled else "disabled",
    )


@router.post("/stores/{store_id}/email/sync_now")
async def sync_email_now(
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> dict:
    """Trigger immediate email sync."""
    result = await db.execute(
        select(EmailAccount).where(
            EmailAccount.store_id == store.id,
            EmailAccount.enabled == True,
        )
    )
    account = result.scalar_one_or_none()

    if not account:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No enabled email account",
        )

    # Trigger sync task
    from shopassist.workers.email_tasks import poll_email_account_task

    task = poll_email_account_task.delay(str(account.id))

    return {
        "status": "triggered",
        "task_id": task.id,
    }


@router.delete("/stores/{store_id}/email_accounts")
async def delete_email_account(
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> dict:
    """Delete email account configuration."""
    result = await db.execute(
        select(EmailAccount).where(EmailAccount.store_id == store.id)
    )
    account = result.scalar_one_or_none()

    if account:
        await db.delete(account)
        await db.commit()

    return {"status": "deleted"}
