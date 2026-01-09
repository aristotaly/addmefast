from __future__ import annotations

from functools import lru_cache


class EmbeddingProviderError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def _load_model():
    try:
        from sentence_transformers import SentenceTransformer  # type: ignore
    except Exception as e:  # pragma: no cover
        raise EmbeddingProviderError(
            "sentence-transformers is not available. Install backend deps: pip install -r backend/requirements.txt"
        ) from e

    # default small model, 384 dims
    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def embed_texts(texts: list[str]) -> list[list[float]]:
    model = _load_model()
    vectors = model.encode(texts, normalize_embeddings=True).tolist()
    return vectors

