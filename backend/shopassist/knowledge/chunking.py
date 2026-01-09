from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    index: int
    content: str


def _approx_tokens(text: str) -> int:
    # cheap approximation without bringing a tokenizer dependency
    return max(1, len(text.split()))


def chunk_text(
    text: str,
    *,
    min_tokens: int = 300,
    max_tokens: int = 800,
    overlap_tokens: int = 80,
) -> list[Chunk]:
    """
    Heading/paragraph-aware-ish chunking (MVP):
    - split by blank lines
    - accumulate paragraphs into chunks sized ~[min_tokens, max_tokens]
    - overlap last overlap_tokens words between chunks
    """
    cleaned = "\n".join([line.rstrip() for line in text.strip().splitlines()]).strip()
    if not cleaned:
        return []

    paras = [p.strip() for p in cleaned.split("\n\n") if p.strip()]
    chunks: list[str] = []
    buf: list[str] = []
    buf_tokens = 0

    def flush() -> None:
        nonlocal buf, buf_tokens
        if not buf:
            return
        chunks.append("\n\n".join(buf).strip())
        buf = []
        buf_tokens = 0

    for p in paras:
        p_tokens = _approx_tokens(p)
        if buf_tokens + p_tokens > max_tokens and buf_tokens >= min_tokens:
            flush()
        buf.append(p)
        buf_tokens += p_tokens

    flush()

    # overlap by words
    out: list[Chunk] = []
    prev_tail_words: list[str] = []
    for i, c in enumerate(chunks):
        words = c.split()
        if i > 0 and prev_tail_words:
            c = " ".join(prev_tail_words) + "\n\n" + c
        out.append(Chunk(index=i, content=c))
        prev_tail_words = words[-overlap_tokens:] if overlap_tokens > 0 else []
    return out

