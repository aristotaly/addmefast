import asyncio
from shopassist.db.session import AsyncSessionLocal
from shopassist.db.models import User, Store, KnowledgeDocument, KnowledgeChunk
from shopassist.core import security
from shopassist.knowledge.embeddings import embedding_service
from sqlalchemy import select

async def seed():
    async with AsyncSessionLocal() as db:
        # Check if exists
        res = await db.execute(select(User).where(User.email == "admin@example.com"))
        if res.scalar_one_or_none():
            print("Data already seeded.")
            return

        # 1. Create User
        user = User(
            email="admin@example.com",
            password_hash=security.get_password_hash("password123"),
            role="admin"
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

        # 2. Create Store
        store = Store(
            owner_user_id=user.id,
            name="Demo Outdoor Shop",
            domain="demo-outdoor.com",
            store_key="demo-key-123"
        )
        db.add(store)
        await db.commit()
        await db.refresh(store)

        # 3. Create Knowledge
        policy_text = """
        Return Policy:
        You can return items within 30 days of delivery.
        Items must be unused and in original packaging.
        Final sale items cannot be returned.
        
        Shipping:
        We ship to US and Canada.
        Free shipping on orders over $100.
        Standard shipping takes 3-5 business days.
        """
        
        doc = KnowledgeDocument(
            store_id=store.id,
            source_type="policy",
            title="General Policy",
            content=policy_text
        )
        db.add(doc)
        await db.commit()
        await db.refresh(doc)
        
        # Embed
        chunk = KnowledgeChunk(
            store_id=store.id,
            document_id=doc.id,
            chunk_index=0,
            content=policy_text,
            embedding=await embedding_service.get_embeddings([policy_text])[0]
        )
        db.add(chunk)
        await db.commit()

        print("Seeding complete.")
        print(f"User: admin@example.com / password123")
        print(f"Store Key: {store.store_key}")

if __name__ == "__main__":
    asyncio.run(seed())
