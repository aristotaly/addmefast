from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from shopassist.api import deps
from shopassist.db.session import get_db
from shopassist.db.models import KnowledgeDocument, KnowledgeChunk, Store
from shopassist.knowledge.chunking import TextChunker
from shopassist.knowledge.embeddings import embedding_service

router = APIRouter()

class DocumentCreate(BaseModel):
    title: str
    content: str
    source_type: str = "manual" # faq, manual

class DocumentResponse(BaseModel):
    id: int
    title: str
    source_type: str

@router.post("/{store_id}/docs", response_model=DocumentResponse)
async def create_document(
    store_id: int,
    doc_in: DocumentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Any = Depends(deps.get_current_user),
) -> Any:
    """
    Add a knowledge document and index it.
    """
    # Verify store ownership
    store_result = await db.execute(select(Store).where(Store.id == store_id, Store.owner_user_id == current_user.id))
    if not store_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Store not found")

    # Save document
    doc = KnowledgeDocument(
        store_id=store_id,
        title=doc_in.title,
        content=doc_in.content,
        source_type=doc_in.source_type
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    
    # Chunk and Embed
    chunker = TextChunker()
    chunks_text = chunker.split_text(doc.content)
    
    if chunks_text:
        embeddings = await embedding_service.get_embeddings(chunks_text)
        
        for i, text in enumerate(chunks_text):
            chunk_db = KnowledgeChunk(
                store_id=store_id,
                document_id=doc.id,
                chunk_index=i,
                content=text,
                embedding=embeddings[i]
            )
            db.add(chunk_db)
        
        await db.commit()
        
    return doc
