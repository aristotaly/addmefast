"""Embedding generation for RAG pipeline."""

from abc import ABC, abstractmethod
from functools import lru_cache
from typing import Any

import httpx

from shopassist.core.config import settings
from shopassist.core.exceptions import EmbeddingError


class Embedder(ABC):
    """Abstract base class for embedding providers."""

    @abstractmethod
    async def embed(self, texts: list[str]) -> list[list[float]]:
        """
        Generate embeddings for a list of texts.

        Args:
            texts: List of text strings to embed

        Returns:
            List of embedding vectors
        """
        pass

    @abstractmethod
    def embed_sync(self, texts: list[str]) -> list[list[float]]:
        """
        Synchronous embedding generation.

        Args:
            texts: List of text strings to embed

        Returns:
            List of embedding vectors
        """
        pass

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Return the embedding dimension."""
        pass


class LocalEmbedder(Embedder):
    """Local embedding using sentence-transformers."""

    def __init__(self, model_name: str | None = None):
        """
        Initialize local embedder.

        Args:
            model_name: Model name (default: all-MiniLM-L6-v2)
        """
        self.model_name = model_name or settings.embedding_model
        self._model: Any = None

    @property
    def model(self) -> Any:
        """Lazy load the model."""
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
        return self._model

    @property
    def dimension(self) -> int:
        """Return the embedding dimension."""
        return self.model.get_sentence_embedding_dimension()

    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings asynchronously (runs sync internally)."""
        return self.embed_sync(texts)

    def embed_sync(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings synchronously."""
        if not texts:
            return []

        try:
            embeddings = self.model.encode(
                texts,
                convert_to_numpy=True,
                normalize_embeddings=True,
            )
            return embeddings.tolist()
        except Exception as e:
            raise EmbeddingError(f"Failed to generate embeddings: {e}")


class OpenAIEmbedder(Embedder):
    """OpenAI-compatible embedding provider."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ):
        """
        Initialize OpenAI embedder.

        Args:
            api_key: OpenAI API key
            base_url: Base URL for API (for compatible providers)
            model: Model name
        """
        self.api_key = api_key or settings.openai_api_key
        self.base_url = (base_url or settings.openai_base_url).rstrip("/")
        self.model = model or "text-embedding-3-small"
        self._dimension = 1536  # Default for text-embedding-3-small

    @property
    def dimension(self) -> int:
        """Return the embedding dimension."""
        return self._dimension

    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings using OpenAI API."""
        if not texts:
            return []

        if not self.api_key:
            raise EmbeddingError("OpenAI API key not configured")

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/embeddings",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "input": texts,
                    },
                    timeout=60.0,
                )

                if response.status_code != 200:
                    raise EmbeddingError(
                        f"OpenAI API error: {response.status_code} - {response.text}"
                    )

                data = response.json()
                # Sort by index to ensure correct order
                embeddings = sorted(data["data"], key=lambda x: x["index"])
                return [e["embedding"] for e in embeddings]

        except httpx.RequestError as e:
            raise EmbeddingError(f"Failed to connect to OpenAI API: {e}")

    def embed_sync(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings synchronously."""
        import asyncio

        return asyncio.run(self.embed(texts))


@lru_cache
def get_embedder() -> Embedder:
    """
    Get the configured embedder instance.

    Returns:
        Embedder instance based on configuration
    """
    if settings.embedding_provider == "openai":
        return OpenAIEmbedder()
    else:
        return LocalEmbedder()
