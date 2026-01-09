from __future__ import annotations

import json

import httpx

from shopassist.core.settings import settings
from shopassist.integrations.llm.base import LLMResult


class OpenAICompatClient:
    """
    OpenAI-compatible adapter using /chat/completions.
    Works with OpenAI or compatible gateways by setting OPENAI_BASE_URL.
    """

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout_s: float = 60.0,
    ) -> None:
        self._api_key = api_key or settings.openai_api_key
        self._base_url = (base_url or settings.openai_base_url).rstrip("/")
        self._timeout = timeout_s

    async def complete_json(self, *, prompt: str, model: str) -> LLMResult:
        if not self._api_key:
            raise RuntimeError("OPENAI_API_KEY is not set")

        url = f"{self._base_url}/chat/completions"
        payload = {
            "model": model,
            "messages": [
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
        headers = {"Authorization": f"Bearer {self._api_key}"}
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        content = data["choices"][0]["message"]["content"]
        json.loads(content)
        return LLMResult(model=model, content=content, meta={"provider": "openai_compat"})

