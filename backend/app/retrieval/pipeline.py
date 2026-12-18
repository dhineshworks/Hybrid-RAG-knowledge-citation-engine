"""Hybrid retrieval orchestrator.

1. Rewrite the query into a standalone search query.
2. Run dense vector search (top 20) + keyword/BM25 search (top 20) in parallel.
3. Merge with Reciprocal Rank Fusion (RRF).
4. Rerank fused candidates with a cross-encoder down to top 5.
5. Produce a full RetrievalTrace for the debug drawer.
"""

from __future__ import annotations

import asyncio
import time
from typing import List, Optional

from app.config import get_settings
from app.models import Chunk, RetrievalCandidate, RetrievalTrace
from app.providers import get_embedding_provider, get_reranker
from app.retrieval.query_rewriter import QueryRewriter
from app.retrieval.rrf import fuse
from app.store import get_store


class HybridRetriever:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._embedder = get_embedding_provider()
        self._reranker = get_reranker()
        self._rewriter = QueryRewriter()

    async def retrieve(
        self,
        query: str,
        conversation_history: list | None = None,
        top_k: Optional[int] = None,
    ) -> RetrievalTrace:
        top_k = top_k or self.settings.rerank_top_k
        trace = RetrievalTrace(query=query)

        # --- 1. Query rewrite ---
        t0 = time.perf_counter()
        rewritten = await self._rewriter.rewrite(query, conversation_history)
        trace.rewritten_query = rewritten
        trace.rewrite_latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        search_query = rewritten or query

        # --- 2. Parallel dense + keyword retrieval ---
        t0 = time.perf_counter()
        query_embedding = await self._embedder.embed(search_query)
        store = get_store()

        dense_coro = store.dense_search(query_embedding, self.settings.dense_top_k)
        keyword_coro = store.keyword_search(search_query, self.settings.keyword_top_k)
        dense_results, keyword_results = await asyncio.gather(dense_coro, keyword_coro)
        trace.dense_latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        trace.dense_results = len(dense_results)
        trace.keyword_results = len(keyword_results)

        # --- 3. RRF fusion ---
        t0 = time.perf_counter()
        candidates = fuse(
            dense_results,
            keyword_results,
            k=self.settings.rrf_k,
        )
        trace.rrf_latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        trace.fused_results = len(candidates)

        # --- 4. Cross-encoder rerank down to top_k ---
        if candidates:
            t0 = time.perf_counter()
            docs = [c.chunk.text for c in candidates]
            scores = await self._reranker.rerank(search_query, docs)
            trace.rerank_latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            # Attach rerank scores and re-sort.
            for cand, score in zip(candidates, scores):
                cand.rerank_score = score
            candidates.sort(key=lambda c: c.rerank_score if c.rerank_score is not None else -1.0, reverse=True)
            candidates = candidates[:top_k]
            for i, c in enumerate(candidates, start=1):
                c.rank = i

        trace.candidates = candidates
        trace.final_results = len(candidates)

        # --- total ---
        total = (
            trace.rewrite_latency_ms
            + trace.dense_latency_ms
            + trace.keyword_latency_ms
            + trace.rrf_latency_ms
            + trace.rerank_latency_ms
        )
        trace.total_latency_ms = round(total, 2)
        return trace
