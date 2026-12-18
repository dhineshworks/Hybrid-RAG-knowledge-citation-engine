"""In-memory (zero-dependency) hybrid store.

Used by default for local development and tests. Implements dense cosine
similarity search and a BM25-style keyword search over the same chunk set,
satisfying the "dual indexing" requirement without external services.
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.config import get_settings
from app.models import Chunk, Document, DocumentStatus
from app.store.base import VectorStore


_TOKEN_RE = re.compile(r"[a-z0-9]+", re.IGNORECASE)


def _tokens(text: str) -> List[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text)]


def _token_freqs(text: str) -> Dict[str, int]:
    freqs: Dict[str, int] = {}
    for t in _tokens(text):
        freqs[t] = freqs.get(t, 0) + 1
    return freqs


def _cosine(a: List[float], b: List[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


class InMemoryVectorStore(VectorStore):
    def __init__(self, embedding_dimension: int) -> None:
        self._dimension = embedding_dimension
        self._chunks: Dict[str, Chunk] = {}
        self._documents: Dict[str, Document] = {}
        # term -> set of chunk ids containing the term (inverted index)
        self._inverted: Dict[str, set] = {}
        # document frequency per term
        self._df: Dict[str, int] = {}

    # -- Document API -------------------------------------------------------
    async def add_document(self, document: Document) -> None:
        self._documents[document.id] = document

    async def get_document(self, doc_id: str) -> Optional[Document]:
        return self._documents.get(doc_id)

    async def list_documents(self) -> List[Document]:
        return sorted(
            self._documents.values(), key=lambda d: d.created_at, reverse=True
        )

    async def update_document_status(
        self, doc_id: str, status: DocumentStatus, **fields
    ) -> None:
        doc = self._documents.get(doc_id)
        if doc:
            for k, v in fields.items():
                if hasattr(doc, k):
                    setattr(doc, k, v)
            doc.status = status
            doc.updated_at = datetime.now(timezone.utc)

    async def delete_document(self, doc_id: str) -> None:
        self._documents.pop(doc_id, None)
        to_remove = [cid for cid, c in self._chunks.items() if c.doc_id == doc_id]
        for cid in to_remove:
            await self.delete_chunk(cid)

    # -- Chunk API ----------------------------------------------------------
    async def add_chunk(self, chunk: Chunk) -> None:
        self._chunks[chunk.id] = chunk
        self._index_chunk(chunk)

    async def add_chunks(self, chunks: List[Chunk]) -> None:
        for c in chunks:
            await self.add_chunk(c)

    async def get_chunk(self, chunk_id: str) -> Optional[Chunk]:
        return self._chunks.get(chunk_id)

    async def delete_chunk(self, chunk_id: str) -> None:
        chunk = self._chunks.pop(chunk_id, None)
        if chunk:
            self._deindex_chunk(chunk)

    async def chunks_for_document(self, doc_id: str) -> List[Chunk]:
        return sorted(
            [c for c in self._chunks.values() if c.doc_id == doc_id],
            key=lambda c: c.chunk_index,
        )

    async def chunk_count(self) -> int:
        return len(self._chunks)

    # -- Search API ---------------------------------------------------------
    async def dense_search(
        self, query_embedding: List[float], top_k: int
    ) -> List[Tuple[Chunk, float]]:
        if not self._chunks:
            return []
        scored = []
        for chunk in self._chunks.values():
            emb = chunk.embedding
            if emb is None:
                continue
            score = _cosine(query_embedding, emb)
            scored.append((chunk, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    async def keyword_search(
        self, query: str, top_k: int
    ) -> List[Tuple[Chunk, float]]:
        if not self._chunks:
            return []
        query_terms = _tokens(query)
        if not query_terms:
            return []
        n = await self.chunk_count()
        scores: List[Tuple[Chunk, float]] = []
        for chunk in self._chunks.values():
            score = self._bm25(query_terms, chunk.tokens, n)
            if score > 0:
                scores.append((chunk, score))
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]

    def _bm25(self, query_terms: List[str], doc_freqs: Dict[str, int], n: int) -> float:
        k1 = 1.5
        b = 0.75
        # Use a fixed avgdl approximation for stability
        avgdl = 100.0
        doc_len = sum(doc_freqs.values())
        score = 0.0
        for term in query_terms:
            df = self._df.get(term, 0)
            if df == 0:
                continue
            idf = math.log((n - df + 0.5) / (df + 0.5) + 1.0)
            tf = doc_freqs.get(term, 0)
            if tf == 0:
                continue
            denom = tf + k1 * (1 - b + b * (doc_len / avgdl))
            score += idf * (tf * (k1 + 1)) / denom
        return score

    # -- Indexing internals -------------------------------------------------
    def _index_chunk(self, chunk: Chunk) -> None:
        freqs = _token_freqs(chunk.text)
        chunk.tokens = freqs
        for term in freqs:
            self._inverted.setdefault(term, set()).add(chunk.id)
            self._df[term] = self._df.get(term, 0) + 1

    def _deindex_chunk(self, chunk: Chunk) -> None:
        for term in list(chunk.tokens.keys()):
            s = self._inverted.get(term)
            if s:
                s.discard(chunk.id)
                if not s:
                    self._inverted.pop(term, None)
                    self._df.pop(term, None)
