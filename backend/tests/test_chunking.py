import pytest
from shopassist.knowledge.chunking import TextChunker

def test_chunking_simple():
    chunker = TextChunker(chunk_size=10, chunk_overlap=0)
    text = "1234567890abcdefghij"
    chunks = chunker.split_text(text)
    assert len(chunks) == 2
    assert chunks[0] == "1234567890"
    assert chunks[1] == "abcdefghij"

def test_chunking_with_overlap():
    chunker = TextChunker(chunk_size=10, chunk_overlap=2)
    text = "1234567890abcdefghij"
    chunks = chunker.split_text(text)
    # 0: 1234567890
    # Next start: 10-2 = 8. "90abcdefgh"
    # Next start: 8+10-2 = 16. "ghij"
    assert len(chunks) >= 2
    assert chunks[0] == "1234567890"
    assert "90" in chunks[1]
