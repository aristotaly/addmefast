"""Tests for text chunking module."""

import pytest

from shopassist.knowledge.chunker import Chunker


class TestChunker:
    """Tests for Chunker class."""

    @pytest.fixture
    def chunker(self):
        """Create a chunker with small chunk size for testing."""
        return Chunker(chunk_size=100, chunk_overlap=20)

    def test_chunk_empty_content(self, chunker):
        """Test chunking empty content."""
        chunks = chunker.chunk_document("")
        assert len(chunks) == 0

    def test_chunk_whitespace_content(self, chunker):
        """Test chunking whitespace-only content."""
        chunks = chunker.chunk_document("   \n\n   ")
        assert len(chunks) == 0

    def test_chunk_short_content(self, chunker):
        """Test chunking content shorter than chunk size."""
        content = "This is a short piece of text."
        chunks = chunker.chunk_document(content, title="Test")
        
        assert len(chunks) == 1
        assert chunks[0].content == content
        assert chunks[0].index == 0
        assert chunks[0].metadata["title"] == "Test"

    def test_chunk_long_content(self, chunker):
        """Test chunking content longer than chunk size."""
        # Create content that will require multiple chunks
        content = "This is a test. " * 50
        chunks = chunker.chunk_document(content)
        
        assert len(chunks) > 1
        for i, chunk in enumerate(chunks):
            assert chunk.index == i

    def test_chunk_with_headers(self, chunker):
        """Test chunking content with markdown headers."""
        content = """# Header 1
        
Some content under header 1.

## Header 2

Some content under header 2.

## Header 3

Some content under header 3.
"""
        chunks = chunker.chunk_document(content)
        
        # Should create chunks, possibly one per section
        assert len(chunks) >= 1

    def test_chunk_preserves_metadata(self, chunker):
        """Test that chunking preserves metadata."""
        content = "Test content for metadata."
        chunks = chunker.chunk_document(
            content,
            title="Test Doc",
            source_type="faq",
            metadata={"custom": "value"},
        )
        
        assert len(chunks) == 1
        assert chunks[0].metadata["title"] == "Test Doc"
        assert chunks[0].metadata["source_type"] == "faq"
        assert chunks[0].metadata["custom"] == "value"

    def test_count_tokens(self, chunker):
        """Test token counting."""
        text = "Hello world, this is a test."
        token_count = chunker.count_tokens(text)
        
        assert token_count > 0
        assert isinstance(token_count, int)

    def test_chunk_indices_sequential(self, chunker):
        """Test that chunk indices are sequential."""
        content = "This is a sentence. " * 100
        chunks = chunker.chunk_document(content)
        
        for i, chunk in enumerate(chunks):
            assert chunk.index == i

    def test_chunk_content_not_empty(self, chunker):
        """Test that no chunks have empty content."""
        content = """First paragraph.

Second paragraph.

Third paragraph.
"""
        chunks = chunker.chunk_document(content)
        
        for chunk in chunks:
            assert chunk.content.strip() != ""
