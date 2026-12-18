"""OpenAI provider for embeddings and chat (LLM).

Requires the `openai` Python package and a valid OPENAI_API_KEY. All calls are
async. Falls back is handled by the provider factory (see providers/__init__.py)
when the key is missing or the SDK is unavailable.
"""

from __future__ import annotations

from typing import List

from app.config import get_settings
from app.providers.base import EmbeddingProvider, LLMProvider

try:  # pragma: no cover - optional dependency
    from openai import AsyncOpenAI
except Exception:  # pragma: no cover
    AsyncOpenAI = None  # type: ignore[assignment]


class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(self) -> None:
        self.settings = get_settings()
        if AsyncOpenAI is None:
            raise ImportError("openai package is required for OpenAI provider")
        if not self.settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not configured")
        self._client = AsyncOpenAI(
            api_key=self.settings.openai_api_key,
            base_url=self.settings.openai_base_url or None,
        )
        self._dimension = self.settings.embedding_dimension

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed(self, text: str) -> List[float]:
        text = text.replace("\n", " ").strip()
        resp = await self._client.embeddings.create(
            model=self.settings.openai_embedding_model,
            input=text,
        )
        return resp.data[0].embedding  # type: ignore[no-any-return]

    async def embed_many(self, texts: List[str]) -> List[List[float]]:
        cleaned = [t.replace("\n", " ").strip() for t in texts]
        resp = await self._client.embeddings.create(
            model=self.settings.openai_embedding_model,
            input=cleaned,
        )
        return [d.embedding for d in resp.data]  # type: ignore[no-any-return]


class OpenAILLMProvider(LLMProvider):
    def __init__(self) -> None:
        self.settings = get_settings()
        if AsyncOpenAI is None:
            raise ImportError("openai package is required for OpenAI provider")
        if not self.settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not configured")
        self._client = AsyncOpenAI(
            api_key=self.settings.openai_api_key,
            base_url=self.settings.openai_base_url or None,
        )

    @property
    def model(self) -> str:
        return self.settings.openai_llm_model

    async def chat(self, messages: List[dict], temperature: float = 0.2) -> str:
        resp = await self._client.chat.completions.create(
            model=self.settings.openai_llm_model,
            messages=messages,  # type: ignore[arg-type]
            temperature=temperature,
            stream=False,
        )
        return resp.choices[0].message.content or ""  # type: ignore[no-any-return]

    async def stream_chat(
        self, messages: List[dict], temperature: float = 0.2
    ):
        resp = await self._client.chat.completions.create(
            model=self.settings.openai_llm_model,
            messages=messages,  # type: ignore[arg-type]
            temperature=temperature,
            stream=True,
        )
        async for chunk in resp:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content  # type: ignore[misc]
