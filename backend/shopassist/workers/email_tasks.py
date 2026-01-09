"""Email polling and processing background tasks."""

import asyncio
import hashlib
import uuid
from datetime import datetime, timezone

from shopassist.workers.celery_app import celery_app


def hash_email(email: str) -> str:
    """Hash email for privacy."""
    return hashlib.sha256(email.lower().strip().encode()).hexdigest()


@celery_app.task(name="poll_email_account")
def poll_email_account_task(email_account_id: str) -> dict:
    """
    Poll an email account for new messages.

    Args:
        email_account_id: EmailAccount UUID string

    Returns:
        Result dict with processed count
    """
    return asyncio.run(_poll_email_account(email_account_id))


async def _poll_email_account(email_account_id: str) -> dict:
    """Async implementation of email polling."""
    from sqlalchemy import select

    from shopassist.db.session import AsyncSessionLocal
    from shopassist.db.models import (
        Customer,
        EmailAccount,
        Message,
        MessageSenderType,
        Store,
        Ticket,
        TicketChannel,
        TicketStatus,
    )
    from shopassist.integrations.email.imap_client import IMAPClient
    from shopassist.integrations.email.parser import EmailParser

    async with AsyncSessionLocal() as db:
        # Get email account
        result = await db.execute(
            select(EmailAccount).where(
                EmailAccount.id == uuid.UUID(email_account_id)
            )
        )
        account = result.scalar_one_or_none()

        if not account or not account.enabled:
            return {"error": "Account not found or disabled"}

        # Get store
        store_result = await db.execute(
            select(Store).where(Store.id == account.store_id)
        )
        store = store_result.scalar_one_or_none()

        if not store:
            return {"error": "Store not found"}

        # Connect to IMAP
        client = IMAPClient(
            host=account.imap_host,
            port=account.imap_port,
            username=account.imap_user,
            password=account.imap_password_encrypted,
            folder=account.folder,
            encrypted=True,
        )

        parser = EmailParser()
        processed = 0

        try:
            await client.connect()

            # Fetch new messages
            async for uid, raw_message in client.fetch_new_messages(
                since_uid=account.last_uid
            ):
                # Parse the email
                parsed = parser.parse(raw_message)

                # Find or create customer
                email_hash = hash_email(parsed.from_email)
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
                        email=parsed.from_email,
                        email_hash=email_hash,
                        name=parsed.from_name,
                    )
                    db.add(customer)
                    await db.flush()

                # Create ticket
                ticket = Ticket(
                    store_id=store.id,
                    customer_id=customer.id,
                    channel=TicketChannel.EMAIL,
                    status=TicketStatus.OPEN,
                    subject=parsed.subject,
                )
                db.add(ticket)
                await db.flush()

                # Create message
                message = Message(
                    ticket_id=ticket.id,
                    sender_type=MessageSenderType.CUSTOMER,
                    content=parsed.body_text,
                    metadata_json={
                        "message_id": parsed.message_id,
                        "in_reply_to": parsed.in_reply_to,
                    },
                )
                db.add(message)

                # Update last UID
                account.last_uid = uid
                processed += 1

                # Mark as read
                await client.mark_as_read(uid)

            # Update last poll time
            account.last_poll_at = datetime.now(timezone.utc)
            await db.commit()

        except Exception as e:
            return {"error": str(e)}

        finally:
            await client.disconnect()

        return {"processed": processed, "last_uid": account.last_uid}


@celery_app.task(name="send_email_reply")
def send_email_reply_task(
    outbound_email_id: str,
) -> dict:
    """
    Send an outbound email reply.

    Args:
        outbound_email_id: OutboundEmail UUID string

    Returns:
        Result dict
    """
    return asyncio.run(_send_email_reply(outbound_email_id))


async def _send_email_reply(outbound_email_id: str) -> dict:
    """Async implementation of sending email reply."""
    from datetime import datetime, timezone

    from sqlalchemy import select

    from shopassist.db.session import AsyncSessionLocal
    from shopassist.db.models import EmailAccount, EmailStatus, OutboundEmail, Store
    from shopassist.integrations.email.smtp_client import SMTPClient

    async with AsyncSessionLocal() as db:
        # Get outbound email
        result = await db.execute(
            select(OutboundEmail).where(
                OutboundEmail.id == uuid.UUID(outbound_email_id)
            )
        )
        outbound = result.scalar_one_or_none()

        if not outbound:
            return {"error": "Outbound email not found"}

        if outbound.status != EmailStatus.DRAFT:
            return {"error": f"Email already in status: {outbound.status}"}

        # Get email account for SMTP settings
        account_result = await db.execute(
            select(EmailAccount).where(
                EmailAccount.store_id == outbound.store_id,
                EmailAccount.enabled == True,
            )
        )
        account = account_result.scalar_one_or_none()

        try:
            if account and account.smtp_host:
                # Use store's SMTP settings
                smtp = SMTPClient(
                    host=account.smtp_host,
                    port=account.smtp_port or 587,
                    username=account.smtp_user or account.imap_user,
                    password=account.smtp_password_encrypted or account.imap_password_encrypted,
                    encrypted=True,
                )
            else:
                # Use default SMTP settings
                smtp = SMTPClient()

            await smtp.send_email(
                to_email=outbound.to_email,
                subject=outbound.subject,
                body=outbound.body,
            )

            outbound.status = EmailStatus.SENT
            outbound.sent_at = datetime.now(timezone.utc)
            await db.commit()

            return {"status": "sent"}

        except Exception as e:
            outbound.status = EmailStatus.FAILED
            outbound.provider_meta_json = {"error": str(e)}
            await db.commit()

            return {"error": str(e)}
