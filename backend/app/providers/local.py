"""Zero-dependency fallback providers.

* DeterministicEmbeddingProvider - hash-based embedding, always works, no key.
* MockLLMProvider - deterministic extractive "answer" built from context, no key.
* IdentityReranker - keeps retrieval order (no re-ranking).

These let CiteFlow AI run and be tested locally without any external API key or
model download. Swap in OpenAI / sentence-transformers / Cohere for production.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import List

from app.config import get_settings
from app.providers.base import EmbeddingProvider, LLMProvider, Reranker

_TOKEN_RE = re.compile(r"[a-z0-9]+", re.IGNORECASE)


def _tokens(text: str) -> List[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text)]


class DeterministicEmbeddingProvider(EmbeddingProvider):
    """Fixed-size pseudo-random embedding derived from a SHA-256 hash of text.

    Stable for a given text (useful for tests), but not semantically meaningful.
    Dimension is configurable via EMBEDDING_DIMENSION (default 384 to match
    common small models for the in-memory store tests).
    """

    def __init__(self, dimension: Optional[int] = None) -> None:
        self.settings = get_settings()
        self._dimension = dimension or self.settings.embedding_dimension or 384

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed(self, text: str) -> List[float]:
        h = hashlib.sha256(text.encode("utf-8")).digest()
        # Expand the hash deterministically to the requested dimension.
        values: List[float] = []
        block = 0
        while len(values) < self._dimension:
            seed = hashlib.sha256(h + block.to_bytes(4, "big")).digest()
            for b in seed:
                values.append((b / 255.0) * 2.0 - 1.0)
            block += 1
        return values[: self._dimension]

    async def embed_many(self, texts: List[str]) -> List[List[float]]:
        return [await self.embed(t) for t in texts]


class MockLLMProvider(LLMProvider):
    """Extractive mock LLM: answers using only the provided context sentences.

    Produces grounded, cited-style output without calling any model. The answer
    quotes the most relevant context sentences and appends a grounding note.
    """

    @property
    def model(self) -> str:
        return "mock-llm-local"

    async def chat(self, messages: List[dict], temperature: float = 0.2) -> str:
        question = ""
        context_parts: List[str] = []
        for m in messages:
            role = m.get("role", "")
            content = m.get("content", "")
            if role == "user":
                question = content
            # System messages carry the retrieved context chunks.
            context_parts.append(content)
        context = "\n".join(context_parts)
        return self._build_answer(question, context)

    async def stream_chat(self, messages: List[dict], temperature: float = 0.2):
        text = await self.chat(messages, temperature=temperature)
        # Stream word by word to simulate real SSE streaming.
        words = re.split(r"(\s+)", text)
        for w in words:
            if w:
                yield w

    @staticmethod
    def _build_answer(question: str, context: str) -> str:
        # Isolate the actual retrieved chunks (after the CONTEXT CHUNKS marker)
        # so grounding-rule instructions are not treated as answerable content.
        marker = "CONTEXT CHUNKS:"
        chunks_text = context.split(marker, 1)[-1] if marker in context else context
        sentences = [s.strip() for s in re.split(r"[.!?]+", chunks_text) if s.strip()]
        # Score sentences by overlap with question words.
        qwords = set(_tokens(question))
        scored = []
        for s in sentences:
            sw = set(_tokens(s))
            overlap = len(qwords & sw)
            if overlap:
                scored.append((overlap, s))
        scored.sort(key=lambda x: x[0], reverse=True)
        # De-duplicate while preserving order.
        seen = set()
        top: List[str] = []
        for _, s in scored:
            if s not in seen:
                seen.add(s)
                top.append(s)
            if len(top) >= 4:
                break
        if top:
            answer = "Based on the provided documents: " + ". ".join(top) + "."
        else:
            answer = (
                "I cannot find this in the provided documents. "
                "The retrieved context does not contain enough information "
                "to answer your question."
            )
        return answer


class IdentityReranker(Reranker):
    """No-op reranker that preserves the RRF order with neutral scores."""

    async def rerank(self, query: str, documents: List[str]) -> List[float]:
        return [1.0 / (i + 1) for i in range(len(documents))]


class FallbackEmbeddingProvider(EmbeddingProvider):
    """Wraps a primary embedding provider and falls back to a deterministic
    provider if the primary fails (e.g. NVIDIA accounts without embeddings
    enabled, transient outages, etc.)."""

    def __init__(self, primary: EmbeddingProvider, fallback: EmbeddingProvider) -> None:
        self._primary = primary
        self._fallback = fallback
        self._dimension = fallback.dimension
        self._using_fallback = False

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed(self, text: str) -> List[float]:
        try:
            return await self._primary.embed(text)
        except Exception:
            if not self._using_fallback:
                self._using_fallback = True
                print(
                    "[embedding] primary provider failed, falling back to "
                    "deterministic embeddings"
                )
            return await self._fallback.embed(text)

    async def embed_many(self, texts: List[str]) -> List[List[float]]:
        try:
            return await self._primary.embed_many(texts)
        except Exception:
            if not self._using_fallback:
                self._using_fallback = True
                print(
                    "[embedding] primary provider failed, falling back to "
                    "deterministic embeddings"
                )
            return await self._fallback.embed_many(texts)
