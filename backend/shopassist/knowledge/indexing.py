from __future__ import annotations

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.db.models import KnowledgeChunk, KnowledgeDocument
from shopassist.knowledge.chunking import chunk_text
from shopassist.knowledge.embeddings import EmbeddingProviderError, embed_texts


async def reindex_document(session: AsyncSession, *, document_id: uuid.UUID) -> int:
    doc = (await session.execute(select(KnowledgeDocument).where(KnowledgeDocument.id == document_id))).scalar_one()

    chunks = chunk_text(doc.content)
    # remove old chunks
    await session.execute(delete(KnowledgeChunk).where(KnowledgeChunk.document_id == document_id))

    if not chunks:
        return 0

    embeddings: list[list[float] | None]
    try:
        vectors = embed_texts([c.content for c in chunks])
        embeddings = [v for v in vectors]
    except EmbeddingProviderError:
        embeddings = [None for _ in chunks]

    for c, emb in zip(chunks, embeddings, strict=True):
        kc = KnowledgeChunk(
            store_id=doc.store_id,
            document_id=document_id,
            chunk_index=c.index,
            content=c.content,
            search_tsv=func.to_tsvector("english", c.content),
            embedding=emb,
            metadata_json={"title": doc.title, "source_type": doc.source_type, "source_id": doc.source_id},
        )
        session.add(kc)

    return len(chunks)


async def reindex_store(session: AsyncSession, *, store_id: uuid.UUID) -> int:
    docs = (
        await session.execute(select(KnowledgeDocument.id).where(KnowledgeDocument.store_id == store_id))
    ).scalars().all()
    total = 0
    for doc_id in docs:
        total += await reindex_document(session, document_id=doc_id)
    return total

