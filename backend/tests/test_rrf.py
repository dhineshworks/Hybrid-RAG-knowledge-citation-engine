"""Unit tests for Reciprocal Rank Fusion."""

from app.models import Chunk
from app.retrieval.rrf import fuse, rrf_score_for_ranks


def _mk_chunk(cid: str, text: str) -> Chunk:
    return Chunk(
        id=cid,
        doc_id="doc1",
        filename="t.pdf",
        chunk_index=0,
        text=text,
    )


def test_rrf_score_formula():
    assert abs(rrf_score_for_ranks([1], k=60) - (1 / 61.0)) < 1e-9
    assert abs(rrf_score_for_ranks([1, 1], k=60) - (2 / 61.0)) < 1e-9
    assert abs(rrf_score_for_ranks([3, 5], k=60) - (1 / 63.0 + 1 / 65.0)) < 1e-9


def test_fuse_deduplicates_and_ranks():
    d1 = _mk_chunk("a", "chunk a")
    d2 = _mk_chunk("b", "chunk b")
    d3 = _mk_chunk("c", "chunk c")

    dense = [(d1, 0.9), (d2, 0.8), (d3, 0.7)]  # a > b > c
    keyword = [(d3, 0.95), (d1, 0.5), (d2, 0.4)]  # c > a > b

    out = fuse(dense, keyword, k=60)
    ids = [c.chunk.id for c in out]
    assert ids == ["a", "c", "b"]  # a: 1/61+1/62, c: 1/61+1/62... verify ordering
    # RRF scores:
    # a: 1/(60+1) + 1/(60+2) = top
    # c: 1/(60+3) + 1/(60+1)
    # b: 1/(60+2) + 1/(60+3)
    assert len(out) == 3
    assert all(c.rank == i + 1 for i, c in enumerate(out))
    # Every chunk flagged with correct sources.
    src = {c.chunk.id: c.sources for c in out}
    assert set(src["a"]) == {"dense", "keyword"}
    assert set(src["b"]) == {"dense", "keyword"}
    assert set(src["c"]) == {"dense", "keyword"}


def test_fuse_empty():
    assert fuse([], [], k=60) == []


def test_fuse_single_source():
    out = fuse([(_mk_chunk("a", "x"), 0.9)], [], k=60)
    assert len(out) == 1
    assert out[0].chunk.id == "a"
    assert out[0].rank == 1
    assert out[0].sources == ["dense"]
    assert out[0].dense_score == 0.9
    assert out[0].keyword_score is None
    assert abs(out[0].rrf_score - (1 / 61.0)) < 1e-9
