"""Store factory.

Selects the in-memory hybrid store (default, zero-dependency) or the
PostgreSQL + pgvector store based on USE_IN_MEMORY_STORE.

The store instance is cached so chunks ingested on one request are visible to
retrieval on the next (the in-memory store is process-local).
"""

from __future__ import annotations

from app.config import get_settings, reset_settings_cache
from app.store.base import VectorStore
from app.store.memory_store import InMemoryVectorStore

try:  # pragma: no cover - optional production dependency
    from app.store.pgvector_store import PgVectorStore
except Exception:  # pragma: no cover
    PgVectorStore = None  # type: ignore[assignment, misc]

_store: VectorStore | None = None


def reset_store() -> None:
    """Clear the cached store (mainly for tests)."""
    global _store
    _store = None


def get_store() -> VectorStore:
    global _store
    if _store is not None:
        return _store
    settings = get_settings()
    if not settings.use_in_memory_store:
        if PgVectorStore is None:
            raise ImportError(
                "PgVectorStore unavailable (psycopg not installed). "
                "Set USE_IN_MEMORY_STORE=true or install psycopg."
            )
        if not settings.database_url:
            raise ValueError(
                "DATABASE_URL is required when USE_IN_MEMORY_STORE=false."
            )
        _store = PgVectorStore()
    else:
        _store = InMemoryVectorStore(embedding_dimension=settings.embedding_dimension)
    return _store
