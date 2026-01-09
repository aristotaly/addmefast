"""Knowledge module - RAG pipeline components."""

from shopassist.knowledge.chunker import Chunker
from shopassist.knowledge.embedder import Embedder, get_embedder
from shopassist.knowledge.retriever import HybridRetriever

__all__ = ["Chunker", "Embedder", "get_embedder", "HybridRetriever"]
