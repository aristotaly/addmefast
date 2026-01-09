#!/usr/bin/env python3
"""
Seed demo data for ShopAssist Autopilot.
Run this script to populate the database with sample data for testing.
"""

import asyncio
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from shopassist.core.security import get_password_hash
from shopassist.db.session import AsyncSessionLocal
from shopassist.db.models import (
    User,
    Store,
    Customer,
    Ticket,
    Message,
    KnowledgeDocument,
    TicketChannel,
    TicketStatus,
    MessageSenderType,
    KnowledgeSourceType,
)
import secrets


async def seed_data():
    """Seed the database with demo data."""
    async with AsyncSessionLocal() as db:
        print("🌱 Seeding demo data...")

        # Create demo user
        print("   Creating demo user...")
        user = User(
            email="demo@shopassist.ai",
            password_hash=get_password_hash("demo123456"),
            name="Demo User",
        )
        db.add(user)
        await db.flush()

        # Create demo store
        print("   Creating demo store...")
        store = Store(
            owner_id=user.id,
            name="Demo Fashion Store",
            domain="demo-fashion.myshopify.com",
            store_key=secrets.token_urlsafe(32),
            settings_json={
                "auto_send_enabled": False,
                "min_confidence_autosend": 0.80,
                "min_similarity_threshold": 0.25,
                "refund_sensitive_mode": True,
                "always_escalate_intents": ["complaint", "legal_threat"],
                "retention_days": 365,
            },
        )
        db.add(store)
        await db.flush()

        # Create demo customer
        print("   Creating demo customer...")
        customer = Customer(
            store_id=store.id,
            email="customer@example.com",
            email_hash="demo_hash_12345",
            name="Jane Smith",
        )
        db.add(customer)
        await db.flush()

        # Create demo tickets
        print("   Creating demo tickets...")
        tickets_data = [
            {
                "channel": TicketChannel.CHAT,
                "status": TicketStatus.OPEN,
                "subject": "Where is my order?",
                "messages": [
                    ("customer", "Hi, I placed an order 3 days ago and haven't received any updates. Order #12345"),
                    ("agent", "I'd be happy to help you track your order! Let me look that up for you. Your order #12345 was shipped yesterday and is expected to arrive within 3-5 business days."),
                ],
            },
            {
                "channel": TicketChannel.EMAIL,
                "status": TicketStatus.PENDING_AGENT,
                "subject": "Return request for blue sweater",
                "messages": [
                    ("customer", "I'd like to return the blue sweater I bought last week. It doesn't fit properly."),
                ],
            },
            {
                "channel": TicketChannel.CHAT,
                "status": TicketStatus.RESOLVED,
                "subject": "Product sizing question",
                "messages": [
                    ("customer", "Does the Summer Dress come in size XL?"),
                    ("agent", "Yes! The Summer Dress is available in sizes XS through XXL. Would you like me to help you find the right size?"),
                    ("customer", "Great, I'll order the XL. Thanks!"),
                ],
            },
        ]

        for ticket_data in tickets_data:
            ticket = Ticket(
                store_id=store.id,
                customer_id=customer.id,
                channel=ticket_data["channel"],
                status=ticket_data["status"],
                subject=ticket_data["subject"],
            )
            db.add(ticket)
            await db.flush()

            for sender, content in ticket_data["messages"]:
                msg = Message(
                    ticket_id=ticket.id,
                    sender_type=MessageSenderType.CUSTOMER if sender == "customer" else MessageSenderType.AGENT,
                    content=content,
                )
                db.add(msg)

        # Create demo knowledge documents
        print("   Creating demo knowledge documents...")
        knowledge_docs = [
            {
                "source_type": KnowledgeSourceType.POLICY,
                "title": "Return Policy",
                "content": """# Return Policy

## General Returns
We accept returns within 30 days of delivery for most items. Items must be:
- Unworn and unwashed
- With original tags attached
- In original packaging

## How to Return
1. Log into your account
2. Go to Order History
3. Select the item(s) to return
4. Print the prepaid return label
5. Drop off at any UPS location

## Refund Timeline
- Refunds are processed within 5-7 business days of receiving your return
- Original payment method will be credited
- Shipping costs are non-refundable unless the item was defective

## Exceptions
The following items are final sale and cannot be returned:
- Swimwear
- Intimates
- Items marked "Final Sale"
- Gift cards
""",
            },
            {
                "source_type": KnowledgeSourceType.POLICY,
                "title": "Shipping Policy",
                "content": """# Shipping Policy

## Domestic Shipping (USA)
- Standard Shipping: 5-7 business days, $5.99 (Free on orders over $75)
- Express Shipping: 2-3 business days, $12.99
- Next Day Shipping: 1 business day, $24.99

## International Shipping
- Canada: 7-14 business days, $15.99
- Europe: 10-21 business days, $24.99
- Asia/Pacific: 14-28 business days, $29.99

## Order Processing
- Orders placed before 2 PM EST ship same day
- Orders placed after 2 PM EST ship next business day
- We do not ship on weekends or holidays

## Tracking
All orders include tracking. You'll receive an email with tracking information once your order ships.
""",
            },
            {
                "source_type": KnowledgeSourceType.FAQ,
                "title": "Frequently Asked Questions",
                "content": """# Frequently Asked Questions

## Orders

### How do I track my order?
You can track your order by logging into your account and visiting Order History, or by clicking the tracking link in your shipping confirmation email.

### Can I change or cancel my order?
Orders can be modified or canceled within 1 hour of placement. After that, they enter our fulfillment process and cannot be changed.

### What payment methods do you accept?
We accept Visa, Mastercard, American Express, Discover, PayPal, Apple Pay, and Shop Pay.

## Products

### How do I find my size?
Check our Size Guide on each product page. If you're between sizes, we recommend sizing up for a more comfortable fit.

### Are your products sustainable?
Yes! We use organic cotton in 80% of our products and all our packaging is 100% recyclable.

## Account

### How do I reset my password?
Click "Forgot Password" on the login page and enter your email. You'll receive a reset link within 5 minutes.

### How do I update my shipping address?
Log into your account, go to Settings > Addresses, and update your information.
""",
            },
            {
                "source_type": KnowledgeSourceType.PRODUCT,
                "title": "Summer Floral Dress",
                "content": """# Summer Floral Dress

## Description
A beautiful lightweight floral dress perfect for summer days. Features a flattering A-line silhouette with adjustable spaghetti straps.

## Details
- 100% organic cotton
- Machine washable
- Fully lined
- Side pockets
- Adjustable straps

## Sizing
- XS: Bust 32", Waist 24", Length 36"
- S: Bust 34", Waist 26", Length 36"
- M: Bust 36", Waist 28", Length 37"
- L: Bust 38", Waist 30", Length 37"
- XL: Bust 40", Waist 32", Length 38"
- XXL: Bust 42", Waist 34", Length 38"

## Price
$89.99

## Care Instructions
Machine wash cold, tumble dry low, iron on low heat if needed.
""",
            },
        ]

        for doc_data in knowledge_docs:
            doc = KnowledgeDocument(
                store_id=store.id,
                source_type=doc_data["source_type"],
                title=doc_data["title"],
                content=doc_data["content"],
            )
            db.add(doc)

        await db.commit()

        print("")
        print("✅ Demo data seeded successfully!")
        print("")
        print("Demo credentials:")
        print(f"   Email: demo@shopassist.ai")
        print(f"   Password: demo123456")
        print("")
        print(f"Store key: {store.store_key}")
        print("")


if __name__ == "__main__":
    asyncio.run(seed_data())
