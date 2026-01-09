import httpx
from typing import Dict, Any, Optional
from shopassist.core.config import settings
import json

class LLMProvider:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.ollama_base = settings.OLLAMA_BASE_URL
        self.openai_key = settings.OPENAI_API_KEY
        
    async def generate(self, prompt: str, system_prompt: str = "", model: str = "") -> str:
        if self.provider == "ollama":
            return await self._generate_ollama(prompt, system_prompt, model or "mistral")
        elif self.provider == "openai":
            return await self._generate_openai(prompt, system_prompt, model or "gpt-3.5-turbo")
        else:
            return "Mock LLM Response"

    async def _generate_ollama(self, prompt: str, system_prompt: str, model: str) -> str:
        async with httpx.AsyncClient() as client:
            try:
                # Use generate endpoint for simple completion or chat for chat format
                # Using chat endpoint is usually better for instruction following
                payload = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    "stream": False
                }
                response = await client.post(f"{self.ollama_base}/api/chat", json=payload, timeout=60.0)
                response.raise_for_status()
                data = response.json()
                return data["message"]["content"]
            except Exception as e:
                print(f"Ollama Error: {e}")
                return f"Error generating response: {e}"

    async def _generate_openai(self, prompt: str, system_prompt: str, model: str) -> str:
        if not self.openai_key:
            return "OpenAI API Key missing"
            
        async with httpx.AsyncClient() as client:
            headers = {"Authorization": f"Bearer {self.openai_key}"}
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.1
            }
            response = await client.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers, timeout=30.0)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

llm_client = LLMProvider()
