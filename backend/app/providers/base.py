"""Abstract provider interfaces for embeddings, LLM, and reranking.

Concrete implementations (OpenAI, sentence-transformers, Cohere, deterministic
fallbacks) are swappable so keys/services are optional for local development.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional, Tuple


class EmbeddingProvider(ABC):
    """Turns text into a dense embedding vector."""

    @property
    @abstractmethod
    def dimension(self) -> int:
        ...

    @abstractmethod
    async def embed(self, text: str) -> List[float]:
        ...

    async def embed_many(self, texts: List[str]) -> List[List[float]]:
        return [await self.embed(t) for t in texts]


class LLMProvider(ABC):
    """Chat/completion provider. Must support streaming for SSE answers."""

    @property
    @abstractmethod
    def model(self) -> str:
        ...

    @abstractmethod
    async def chat(self, messages: List[dict], temperature: float = 0.2) -> str:
        ...

    async def stream_chat(
        self, messages: List[dict], temperature: float = 0.2
    ):
        """Yield text chunks. Default implementation buffers the full chat."""
        text = await self.chat(messages, temperature=temperature)
        yield text


class Reranker(ABC):
    """Re-orders retrieval candidates by cross-encoded relevance."""

    @abstractmethod
    async def rerank(
        self, query: str, documents: List[str]
    ) -> List[float]:
        """Return a relevance score (higher = more relevant) per document."""
        ...
