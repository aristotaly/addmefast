from __future__ import annotations

from __future__ import annotations

import asyncio
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.db.session import get_sessionmaker
from shopassist.integrations.email.imap_poller import poll_email_account
from shopassist.integrations.shopify.sync import sync_shopify_to_knowledge
from shopassist.knowledge.indexing import reindex_store
from shopassist.workers.celery_app import celery_app


@celery_app.task(name="shopassist.noop")
def noop() -> str:
    return "ok"


async def _with_session(fn, *args, **kwargs):
    async_session = get_sessionmaker()
    async with async_session() as session:  # type: AsyncSession
        return await fn(session, *args, **kwargs)


@celery_app.task(name="shopassist.shopify.sync")
def shopify_sync_task(store_id: str) -> dict:
    sid = uuid.UUID(store_id)

    async def _run(session: AsyncSession):
        counts = await sync_shopify_to_knowledge(session, store_id=sid)
        chunks = await reindex_store(session, store_id=sid)
        await session.commit()
        return {"counts": counts, "chunks_indexed": chunks}

    return asyncio.run(_with_session(_run))


@celery_app.task(name="shopassist.knowledge.reindex")
def knowledge_reindex_task(store_id: str) -> dict:
    sid = uuid.UUID(store_id)

    async def _run(session: AsyncSession):
        chunks = await reindex_store(session, store_id=sid)
        await session.commit()
        return {"chunks_indexed": chunks}

    return asyncio.run(_with_session(_run))


@celery_app.task(name="shopassist.email.poll_account")
def email_poll_account_task(account_id: str) -> dict:
    aid = uuid.UUID(account_id)

    async def _run(session: AsyncSession):
        return await poll_email_account(session, account_id=aid)

    return asyncio.run(_with_session(_run))

