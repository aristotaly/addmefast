from __future__ import annotations

import asyncio
import os
import secrets
import sys
import uuid
from pathlib import Path

from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from shopassist.core.auth import hash_password
from shopassist.core.settings import Settings
from shopassist.db.models import KnowledgeDocument, Store, StoreSettings, User
from shopassist.db.session import get_engine, get_sessionmaker
from shopassist.knowledge.indexing import reindex_store


async def main() -> None:
    """
    Seeds:
    - a demo owner user
    - a demo store
    - a sample FAQ document
    - triggers reindex
    """
    settings = Settings()  # loads backend/.env if present
    engine = get_engine()
    sessionmaker = get_sessionmaker()

    demo_email = os.environ.get("DEMO_EMAIL", "owner@demo.local")
    demo_password = os.environ.get("DEMO_PASSWORD", "password1234")

    async with sessionmaker() as session:
        user = (await session.execute(select(User).where(User.email == demo_email))).scalar_one_or_none()
        if user is None:
            user = User(email=demo_email, password_hash=hash_password(demo_password))
            session.add(user)
            await session.flush()

        store = (
            await session.execute(select(Store).where(Store.owner_user_id == user.id, Store.name == "Demo Store"))
        ).scalar_one_or_none()
        if store is None:
            store = Store(
                owner_user_id=user.id,
                name="Demo Store",
                domain="demo.myshopify.com",
                store_key=secrets.token_urlsafe(24),
            )
            session.add(store)
            await session.flush()

            session.add(
                StoreSettings(
                    store_id=store.id,
                    auto_send_enabled=False,
                    min_confidence_autosend=0.80,
                    min_similarity_threshold=0.25,
                    refund_sensitive_mode=True,
                    escalation_keywords=[],
                    always_escalate_intents=["complaint", "legal_threat"],
                    retention_days=180,
                )
            )

        sample_path = ROOT / "docs" / "sample_store_data" / "faq.md"
        with sample_path.open("r", encoding="utf-8") as f:
            content = f.read()

        doc = KnowledgeDocument(
            store_id=store.id,
            source_type="faq",
            source_id=str(uuid.uuid4()),
            title="Demo FAQ",
            content=content,
            version=1,
        )
        session.add(doc)
        await session.commit()

        chunks = await reindex_store(session, store_id=store.id)
        await session.commit()

        print("Seeded demo data:")
        print(f"  user: {demo_email} / {demo_password}")
        print(f"  store_id: {store.id}")
        print(f"  store_key (widget): {store.store_key}")
        print(f"  chunks_indexed: {chunks}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())

