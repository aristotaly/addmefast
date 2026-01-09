import asyncio
import imaplib
import email
from email.header import decode_header
from sqlalchemy import select
from shopassist.db.session import AsyncSessionLocal
from shopassist.db.models import EmailAccount, Ticket, Message, Customer, Store
from shopassist.core.config import settings

# Note: In a real production app, this would be a robust worker (Celery task)
# that handles connection errors, locks, and concurrency.
# This is a simplified async poller for the MVP.

async def process_email_inbox():
    async with AsyncSessionLocal() as db:
        # Get all enabled email accounts
        result = await db.execute(select(EmailAccount).where(EmailAccount.enabled == True))
        accounts = result.scalars().all()
        
        for account in accounts:
            try:
                await _poll_account(db, account)
            except Exception as e:
                print(f"Error polling account {account.id}: {e}")

async def _poll_account(db, account: EmailAccount):
    # Decrypt password (stubbed)
    password = account.imap_password_encrypted 
    
    # Connect IMAP
    mail = imaplib.IMAP4_SSL(account.imap_host)
    mail.login(account.imap_user, password)
    mail.select(account.folder)
    
    # Search for new emails (UNSEEN)
    status, messages = mail.search(None, 'UNSEEN')
    if status != 'OK':
        return
        
    for num in messages[0].split():
        status, msg_data = mail.fetch(num, '(RFC822)')
        for response_part in msg_data:
            if isinstance(response_part, tuple):
                msg = email.message_from_bytes(response_part[1])
                
                # Decode Subject
                subject, encoding = decode_header(msg["Subject"])[0]
                if isinstance(subject, bytes):
                    subject = subject.decode(encoding if encoding else "utf-8")
                
                # Decode Sender
                from_header = msg.get("From")
                # Parse email address from header (simplified)
                sender_email = from_header.split("<")[-1].replace(">", "")
                
                # Get Body
                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() == "text/plain":
                            body = part.get_payload(decode=True).decode()
                            break
                else:
                    body = msg.get_payload(decode=True).decode()
                
                # Create Ticket Logic
                # 1. Find or Create Customer
                cust_res = await db.execute(select(Customer).where(Customer.email == sender_email, Customer.store_id == account.store_id))
                customer = cust_res.scalar_one_or_none()
                if not customer:
                    customer = Customer(store_id=account.store_id, email=sender_email)
                    db.add(customer)
                    await db.commit()
                    await db.refresh(customer)
                
                # 2. Create Ticket
                ticket = Ticket(
                    store_id=account.store_id,
                    customer_id=customer.id,
                    channel="email",
                    subject=subject,
                    status="open"
                )
                db.add(ticket)
                await db.commit()
                await db.refresh(ticket)
                
                # 3. Add Message
                message = Message(
                    ticket_id=ticket.id,
                    sender_type="customer",
                    content=body
                )
                db.add(message)
                await db.commit()
                
                # 4. Trigger Agent (Async in real world, calling directly here for MVP structure)
                # from shopassist.automation.orchestrator import AgentOrchestrator
                # orchestrator = AgentOrchestrator(db, ticket)
                # await orchestrator.run(body)
    
    mail.close()
    mail.logout()
