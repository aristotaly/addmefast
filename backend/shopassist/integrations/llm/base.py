from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class LLMResult:
    model: str
    content: str
    meta: dict


class LLMClient(Protocol):
    async def complete_json(self, *, prompt: str, model: str) -> LLMResult: ...

