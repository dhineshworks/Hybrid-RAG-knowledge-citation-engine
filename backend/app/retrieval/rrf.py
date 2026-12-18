"""Reciprocal Rank Fusion (RRF) for merging dense + keyword result sets.

RRF score for a document d across multiple result lists:
    RRF(d) = sum( 1 / (k + r_d) )
where r_d is the rank of d in a list (1-based) and k is a constant (default 60).
"""

from __future__ import annotations

from typing import Dict, List, Tuple

from app.models import Chunk, RetrievalCandidate


def fuse(
    dense: List[Tuple[Chunk, float]],
    keyword: List[Tuple[Chunk, float]],
    k: int = 60,
) -> List[RetrievalCandidate]:
    """Merge dense and keyword rankings into RRF-ordered candidates.

    Args:
        dense: list of (chunk, score) sorted by descending vector similarity.
        keyword: list of (chunk, score) sorted by descending BM25/ts_rank.
        k: RRF constant (higher = more weight to top ranks).

    Returns:
        List of RetrievalCandidate sorted by descending RRF score, deduplicated
        by chunk id. `sources` marks which list(s) each chunk appeared in.
    """
    ranks: Dict[str, Dict[str, object]] = {}
    dense_rank: Dict[str, int] = {}
    keyword_rank: Dict[str, int] = {}

    dense_scores: Dict[str, float] = {chunk.id: score for chunk, score in dense}
    keyword_scores: Dict[str, float] = {chunk.id: score for chunk, score in keyword}

    for rank, (chunk, _score) in enumerate(dense, start=1):
        dense_rank[chunk.id] = rank
        ranks.setdefault(chunk.id, {"chunk": chunk, "sources": set()})
        ranks[chunk.id]["sources"].add("dense")

    for rank, (chunk, _score) in enumerate(keyword, start=1):
        keyword_rank[chunk.id] = rank
        ranks.setdefault(chunk.id, {"chunk": chunk, "sources": set()})
        ranks[chunk.id]["sources"].add("keyword")

    candidates: List[RetrievalCandidate] = []
    for cid, info in ranks.items():
        chunk: Chunk = info["chunk"]  # type: ignore[assignment]
        sources: set = info["sources"]  # type: ignore[assignment]
        rrf_score = 0.0
        if cid in dense_rank:
            rrf_score += 1.0 / (k + dense_rank[cid])
        if cid in keyword_rank:
            rrf_score += 1.0 / (k + keyword_rank[cid])
        candidates.append(
            RetrievalCandidate(
                chunk=chunk,
                dense_score=dense_scores.get(cid) if cid in dense_rank else None,
                keyword_score=keyword_scores.get(cid) if cid in keyword_rank else None,
                rrf_score=rrf_score,
                sources=sorted(sources),
                rank=0,  # assigned after sort
            )
        )

    candidates.sort(key=lambda c: c.rrf_score, reverse=True)
    for i, c in enumerate(candidates, start=1):
        c.rank = i
    return candidates


def rrf_score_for_ranks(ranks: List[int], k: int = 60) -> float:
    """Compute RRF score for a single document across given per-list ranks."""
    return sum(1.0 / (k + r) for r in ranks)
