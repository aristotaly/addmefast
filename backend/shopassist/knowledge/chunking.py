from typing import List

class TextChunker:
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split_text(self, text: str) -> List[str]:
        if not text:
            return []
        
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = start + self.chunk_size
            if end >= text_len:
                chunks.append(text[start:])
                break
            
            # Try to find a natural break point (newline, period, space)
            # This is a simplified version.
            # Look for last newline in the window
            last_newline = text.rfind('\n', start, end)
            if last_newline != -1 and last_newline > start:
                end = last_newline + 1
            else:
                last_period = text.rfind('. ', start, end)
                if last_period != -1 and last_period > start:
                    end = last_period + 2
                else:
                    last_space = text.rfind(' ', start, end)
                    if last_space != -1 and last_space > start:
                        end = last_space + 1
            
            chunks.append(text[start:end])
            start = end - self.chunk_overlap
            
        return chunks
