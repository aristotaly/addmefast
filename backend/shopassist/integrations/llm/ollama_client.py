from __future__ import annotations

import json

import httpx

from shopassist.core.settings import settings
from shopassist.integrations.llm.base import LLMResult


class OllamaClient:
    """
    Minimal Ollama adapter using /api/chat.
    Requires a local Ollama server and the model pulled (e.g. `ollama pull llama3.1`).
    """

    def __init__(self, *, base_url: str | None = None, timeout_s: float = 60.0) -> None:
        self._base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self._timeout = timeout_s

    async def complete_json(self, *, prompt: str, model: str) -> LLMResult:
        url = f"{self._base_url}/api/chat"
        payload = {
            "model": model,
            "messages": [
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "format": "json",
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()

        content = data.get("message", {}).get("content", "")
        # ensure it's valid JSON, but return raw content for caller to validate schema
        json.loads(content)
        return LLMResult(model=model, content=content, meta={"provider": "ollama"})

