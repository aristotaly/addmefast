from __future__ import annotations

import imaplib
import uuid
from email import message_from_bytes
from email.header import decode_header
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.db.models import Customer, EmailAccount, Message, SenderType, Ticket, TicketChannel
from shopassist.integrations.email.parser import extract_text
from shopassist.security.crypto import decrypt_str
from shopassist.tickets.agent_orchestrator import run_agent_for_ticket


def _decode_header(value: str | None) -> str:
    if not value:
        return ""
    parts = decode_header(value)
    out: list[str] = []
    for part, enc in parts:
        if isinstance(part, bytes):
            out.append(part.decode(enc or "utf-8", errors="replace"))
        else:
            out.append(part)
    return "".join(out)


async def poll_email_account(session: AsyncSession, *, account_id: uuid.UUID, max_messages: int = 10) -> dict[str, Any]:
    acct = (await session.execute(select(EmailAccount).where(EmailAccount.id == account_id))).scalar_one()
    if not acct.enabled:
        return {"status": "disabled"}

    password = decrypt_str(acct.imap_password_encrypted)
    imap = imaplib.IMAP4_SSL(acct.imap_host)
    imap.login(acct.imap_user, password)
    imap.select(acct.folder)

    # Fetch UIDs greater than last_uid
    typ, data = imap.uid("SEARCH", None, f"(UID {acct.last_uid + 1}:*)")
    if typ != "OK":
        imap.logout()
        return {"status": "error", "detail": "search failed"}

    uids = [int(x) for x in data[0].split() if x]
    processed = 0
    newest_uid = acct.last_uid

    for uid in uids[:max_messages]:
        typ, msg_data = imap.uid("FETCH", str(uid), "(RFC822)")
        if typ != "OK" or not msg_data or not msg_data[0]:
            continue
        raw = msg_data[0][1]
        em = message_from_bytes(raw)

        from_addr = _decode_header(em.get("From"))
        subject = _decode_header(em.get("Subject")) or "(no subject)"
        body = extract_text(em)

        # Minimal: use From as customer email if possible (best-effort parse)
        customer_email = ""
        if "<" in from_addr and ">" in from_addr:
            customer_email = from_addr.split("<", 1)[1].split(">", 1)[0].strip()
        else:
            customer_email = from_addr.strip()

        customer_id = None
        if customer_email and "@" in customer_email:
            customer = (
                await session.execute(
                    select(Customer).where(Customer.store_id == acct.store_id, Customer.email == customer_email)
                )
            ).scalar_one_or_none()
            if customer is None:
                customer = Customer(store_id=acct.store_id, email=customer_email, name=None)
                session.add(customer)
                await session.flush()
            customer_id = customer.id

        ticket = Ticket(
            store_id=acct.store_id,
            customer_id=customer_id,
            channel=TicketChannel.email,
            subject=subject,
        )
        session.add(ticket)
        await session.flush()

        session.add(
            Message(
                ticket_id=ticket.id,
                sender_type=SenderType.customer,
                content=body or "(empty email body)",
                metadata_json={"from": from_addr, "subject": subject, "imap_uid": uid},
            )
        )
        await session.commit()

        # Draft agent reply (stored as agent message + agent run)
        await run_agent_for_ticket(session, ticket_id=ticket.id, customer_message=body or subject)

        processed += 1
        newest_uid = max(newest_uid, uid)

    acct.last_uid = newest_uid
    await session.commit()
    imap.logout()
    return {"status": "ok", "processed": processed, "last_uid": newest_uid}

