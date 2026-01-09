from __future__ import annotations

from shopassist.knowledge.chunking import chunk_text


def test_chunking_returns_chunks_for_long_text() -> None:
    text = "\n\n".join([("Paragraph " + str(i) + " " + ("word " * 120)).strip() for i in range(20)])
    chunks = chunk_text(text, min_tokens=200, max_tokens=400, overlap_tokens=20)
    assert len(chunks) >= 2
    assert chunks[0].index == 0
    assert chunks[0].content
    assert chunks[1].content


def test_chunking_empty_returns_empty() -> None:
    assert chunk_text("") == []
    assert chunk_text("   \n\n  ") == []

