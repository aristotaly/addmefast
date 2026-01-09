"""Text chunking for RAG pipeline."""

import re
from dataclasses import dataclass
from typing import Iterator

import tiktoken

from shopassist.core.config import settings


@dataclass
class Chunk:
    """A chunk of text with metadata."""

    content: str
    index: int
    start_char: int
    end_char: int
    metadata: dict


class Chunker:
    """Text chunker that splits documents into overlapping chunks."""

    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
        encoding_name: str = "cl100k_base",
    ):
        """
        Initialize the chunker.

        Args:
            chunk_size: Target chunk size in tokens
            chunk_overlap: Overlap between chunks in tokens
            encoding_name: Tiktoken encoding name
        """
        self.chunk_size = chunk_size or settings.rag_chunk_size
        self.chunk_overlap = chunk_overlap or settings.rag_chunk_overlap
        self.encoding = tiktoken.get_encoding(encoding_name)

    def count_tokens(self, text: str) -> int:
        """Count the number of tokens in text."""
        return len(self.encoding.encode(text))

    def chunk_document(
        self,
        content: str,
        title: str = "",
        source_type: str = "",
        metadata: dict | None = None,
    ) -> list[Chunk]:
        """
        Chunk a document into overlapping pieces.

        Args:
            content: The document content to chunk
            title: Document title for context
            source_type: Type of source (product, policy, faq, manual)
            metadata: Additional metadata to include

        Returns:
            List of Chunk objects
        """
        if not content.strip():
            return []

        # Clean the content
        content = self._clean_text(content)

        # Split by headers first, then by paragraphs
        sections = self._split_by_headers(content)

        chunks = []
        chunk_index = 0

        for section in sections:
            section_chunks = self._chunk_section(
                section,
                start_index=chunk_index,
                title=title,
                source_type=source_type,
                metadata=metadata or {},
            )
            chunks.extend(section_chunks)
            chunk_index += len(section_chunks)

        return chunks

    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        # Normalize whitespace
        text = re.sub(r"\s+", " ", text)
        # Remove excessive newlines
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _split_by_headers(self, content: str) -> list[str]:
        """Split content by markdown headers."""
        # Match markdown headers (# to ######)
        header_pattern = r"^(#{1,6}\s+.+)$"

        sections = []
        current_section = []

        for line in content.split("\n"):
            if re.match(header_pattern, line.strip()):
                if current_section:
                    sections.append("\n".join(current_section))
                current_section = [line]
            else:
                current_section.append(line)

        if current_section:
            sections.append("\n".join(current_section))

        # If no headers found, return content as single section
        if not sections:
            return [content]

        return sections

    def _chunk_section(
        self,
        section: str,
        start_index: int,
        title: str,
        source_type: str,
        metadata: dict,
    ) -> list[Chunk]:
        """Chunk a section into smaller pieces."""
        chunks = []

        # If section is small enough, return as single chunk
        token_count = self.count_tokens(section)
        if token_count <= self.chunk_size:
            chunks.append(
                Chunk(
                    content=section.strip(),
                    index=start_index,
                    start_char=0,
                    end_char=len(section),
                    metadata={
                        "title": title,
                        "source_type": source_type,
                        "token_count": token_count,
                        **metadata,
                    },
                )
            )
            return chunks

        # Split by paragraphs
        paragraphs = self._split_by_paragraphs(section)

        # Group paragraphs into chunks with overlap
        current_chunk_parts: list[str] = []
        current_tokens = 0
        current_start = 0
        char_position = 0
        chunk_idx = start_index

        for para in paragraphs:
            para_tokens = self.count_tokens(para)

            # If single paragraph is too long, split by sentences
            if para_tokens > self.chunk_size:
                # Flush current chunk first
                if current_chunk_parts:
                    chunk_content = "\n\n".join(current_chunk_parts)
                    chunks.append(
                        Chunk(
                            content=chunk_content.strip(),
                            index=chunk_idx,
                            start_char=current_start,
                            end_char=char_position,
                            metadata={
                                "title": title,
                                "source_type": source_type,
                                "token_count": current_tokens,
                                **metadata,
                            },
                        )
                    )
                    chunk_idx += 1
                    current_chunk_parts = []
                    current_tokens = 0

                # Split paragraph by sentences
                sentence_chunks = self._chunk_by_sentences(
                    para,
                    chunk_idx,
                    char_position,
                    title,
                    source_type,
                    metadata,
                )
                chunks.extend(sentence_chunks)
                chunk_idx += len(sentence_chunks)
                current_start = char_position + len(para)
            elif current_tokens + para_tokens > self.chunk_size:
                # Flush current chunk
                if current_chunk_parts:
                    chunk_content = "\n\n".join(current_chunk_parts)
                    chunks.append(
                        Chunk(
                            content=chunk_content.strip(),
                            index=chunk_idx,
                            start_char=current_start,
                            end_char=char_position,
                            metadata={
                                "title": title,
                                "source_type": source_type,
                                "token_count": current_tokens,
                                **metadata,
                            },
                        )
                    )
                    chunk_idx += 1

                    # Keep last paragraph for overlap
                    if current_chunk_parts:
                        overlap_para = current_chunk_parts[-1]
                        overlap_tokens = self.count_tokens(overlap_para)
                        if overlap_tokens <= self.chunk_overlap:
                            current_chunk_parts = [overlap_para, para]
                            current_tokens = overlap_tokens + para_tokens
                        else:
                            current_chunk_parts = [para]
                            current_tokens = para_tokens
                    else:
                        current_chunk_parts = [para]
                        current_tokens = para_tokens
                    current_start = char_position
            else:
                current_chunk_parts.append(para)
                current_tokens += para_tokens

            char_position += len(para) + 2  # +2 for \n\n

        # Flush remaining
        if current_chunk_parts:
            chunk_content = "\n\n".join(current_chunk_parts)
            chunks.append(
                Chunk(
                    content=chunk_content.strip(),
                    index=chunk_idx,
                    start_char=current_start,
                    end_char=char_position,
                    metadata={
                        "title": title,
                        "source_type": source_type,
                        "token_count": current_tokens,
                        **metadata,
                    },
                )
            )

        return chunks

    def _split_by_paragraphs(self, text: str) -> list[str]:
        """Split text by paragraphs (double newlines)."""
        paragraphs = re.split(r"\n\n+", text)
        return [p.strip() for p in paragraphs if p.strip()]

    def _chunk_by_sentences(
        self,
        text: str,
        start_index: int,
        char_offset: int,
        title: str,
        source_type: str,
        metadata: dict,
    ) -> list[Chunk]:
        """Chunk long text by sentences."""
        # Simple sentence splitting
        sentence_pattern = r"(?<=[.!?])\s+"
        sentences = re.split(sentence_pattern, text)

        chunks = []
        current_sentences: list[str] = []
        current_tokens = 0
        current_start = char_offset
        char_position = char_offset
        chunk_idx = start_index

        for sentence in sentences:
            sentence_tokens = self.count_tokens(sentence)

            if current_tokens + sentence_tokens > self.chunk_size and current_sentences:
                chunk_content = " ".join(current_sentences)
                chunks.append(
                    Chunk(
                        content=chunk_content.strip(),
                        index=chunk_idx,
                        start_char=current_start,
                        end_char=char_position,
                        metadata={
                            "title": title,
                            "source_type": source_type,
                            "token_count": current_tokens,
                            **metadata,
                        },
                    )
                )
                chunk_idx += 1

                # Overlap: keep last sentence
                current_sentences = [current_sentences[-1], sentence]
                current_tokens = self.count_tokens(current_sentences[0]) + sentence_tokens
                current_start = char_position
            else:
                current_sentences.append(sentence)
                current_tokens += sentence_tokens

            char_position += len(sentence) + 1

        # Flush remaining
        if current_sentences:
            chunk_content = " ".join(current_sentences)
            chunks.append(
                Chunk(
                    content=chunk_content.strip(),
                    index=chunk_idx,
                    start_char=current_start,
                    end_char=char_position,
                    metadata={
                        "title": title,
                        "source_type": source_type,
                        "token_count": current_tokens,
                        **metadata,
                    },
                )
            )

        return chunks
