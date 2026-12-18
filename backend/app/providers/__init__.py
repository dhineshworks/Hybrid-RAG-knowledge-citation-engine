"""Provider factory.

Selects the embedding, LLM, and reranker implementations based on settings and
what is installed. Falls back to zero-dependency local implementations when API
keys or optional packages are missing, so CiteFlow AI always starts.
"""

from __future__ import annotations

from typing import Optional

from app.config import get_settings
from app.providers.base import EmbeddingProvider, LLMProvider, Reranker
from app.providers.local import (
    DeterministicEmbeddingProvider,
    FallbackEmbeddingProvider,
    IdentityReranker,
    MockLLMProvider,
)

try:  # pragma: no cover - optional dependency
    from app.providers.openai import OpenAIEmbeddingProvider, OpenAILLMProvider
except Exception:  # pragma: no cover
    OpenAIEmbeddingProvider = None  # type: ignore[assignment, misc]
    OpenAILLMProvider = None  # type: ignore[assignment, misc]

try:  # pragma: no cover - optional dependency
    from sentence_transformers import CrossEncoder
except Exception:  # pragma: no cover
    CrossEncoder = None  # type: ignore[assignment]


class CrossEncoderReranker(Reranker):
    """Local cross-encoder reranker via sentence-transformers."""

    def __init__(self, model_name: str) -> None:
        if CrossEncoder is None:
            raise ImportError("sentence-transformers is required for CrossEncoderReranker")
        self._model = CrossEncoder(model_name)

    async def rerank(self, query: str, documents: List[str]) -> List[float]:
        if not documents:
            return []
        pairs = [[query, d] for d in documents]
        scores = self._model.predict(pairs)  # type: ignore[no-any-return]
        return [float(s) for s in scores]


class CohereReranker(Reranker):
    """Cohere Rerank API reranker (optional)."""

    def __init__(self, api_key: str, model_name: str) -> None:
        try:  # pragma: no cover - optional dependency
            import cohere
        except Exception as exc:  # pragma: no cover
            raise ImportError("cohere package is required for CohereReranker") from exc
        self._client = cohere.AsyncClient(api_key)
        self._model = model_name

    async def rerank(self, query: str, documents: List[str]) -> List[float]:
        if not documents:
            return []
        resp = await self._client.rerank(
            model=self._model, query=query, documents=documents, top_n=len(documents)
        )
        # cohere returns results in relevance order; map back to original indices.
        scores = [0.0] * len(documents)
        for r in resp.results:  # type: ignore[attr-defined]
            scores[r.index] = float(r.relevance_score)  # type: ignore[attr-defined]
        return scores


def get_embedding_provider() -> EmbeddingProvider:
    settings = get_settings()
    # Prefer OpenAI when a key is configured and the SDK is installed, but wrap
    # it in a deterministic fallback so the system keeps working if the remote
    # embedding endpoint is unavailable (e.g. NVIDIA accounts without embeddings
    # enabled).
    if settings.openai_api_key and OpenAIEmbeddingProvider is not None:
        try:
            primary = OpenAIEmbeddingProvider()  # type: ignore[call-arg]
            return FallbackEmbeddingProvider(
                primary,
                DeterministicEmbeddingProvider(dimension=settings.embedding_dimension),
            )
        except Exception:
            pass  # fall through to deterministic
    return DeterministicEmbeddingProvider(dimension=settings.embedding_dimension)


def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    if settings.openai_api_key and OpenAILLMProvider is not None:
        try:
            return OpenAILLMProvider()  # type: ignore[call-arg]
        except Exception:
            pass
    return MockLLMProvider()


def get_reranker() -> Reranker:
    settings = get_settings()
    if settings.cohere_api_key:
        try:
            return CohereReranker(settings.cohere_api_key, settings.cohere_rerank_model)
        except Exception:
            pass
    if CrossEncoder is not None:
        try:
            return CrossEncoderReranker(settings.cross_encoder_model)
        except Exception:
            pass
    return IdentityReranker()
