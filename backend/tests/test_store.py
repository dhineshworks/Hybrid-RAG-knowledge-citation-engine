"""Unit tests for the in-memory hybrid store (dense + keyword search)."""

import pytest

from app.models import Chunk, Document
from app.store.memory_store import InMemoryVectorStore


@pytest.fixture
def store():
    return InMemoryVectorStore(embedding_dimension=4)


@pytest.mark.asyncio
async def test_add_and_dense_search(store):
    await store.add_document(Document(id="d1", filename="a.pdf", content_type="application/pdf", size_bytes=1))
    chunks = [
        Chunk(id="c1", doc_id="d1", filename="a.pdf", chunk_index=0, text="apple banana cherry", embedding=[1, 0, 0, 0]),
        Chunk(id="c2", doc_id="d1", filename="a.pdf", chunk_index=1, text="dog elephant frog", embedding=[0, 1, 0, 0]),
        Chunk(id="c3", doc_id="d1", filename="a.pdf", chunk_index=2, text="apple dog grape", embedding=[1, 1, 0, 0]),
    ]
    await store.add_chunks(chunks)

    results = await store.dense_search([1, 0, 0, 0], top_k=2)
    ids = [c.id for c, _ in results]
    assert "c1" in ids
    assert results[0][0].id == "c1"  # exact match scores highest


@pytest.mark.asyncio
async def test_keyword_search(store):
    await store.add_document(Document(id="d1", filename="a.pdf", content_type="application/pdf", size_bytes=1))
    chunks = [
        Chunk(id="c1", doc_id="d1", filename="a.pdf", chunk_index=0, text="alpha beta gamma"),
        Chunk(id="c2", doc_id="d1", filename="a.pdf", chunk_index=1, text="delta epsilon zeta"),
    ]
    await store.add_chunks(chunks)

    results = await store.keyword_search("alpha gamma", top_k=5)
    ids = [c.id for c, _ in results]
    assert "c1" in ids


@pytest.mark.asyncio
async def test_chunks_for_document_and_count(store):
    await store.add_document(Document(id="d1", filename="a.pdf", content_type="application/pdf", size_bytes=1))
    chunks = [
        Chunk(id="c1", doc_id="d1", filename="a.pdf", chunk_index=0, text="one"),
        Chunk(id="c2", doc_id="d1", filename="a.pdf", chunk_index=1, text="two"),
    ]
    await store.add_chunks(chunks)
    assert await store.chunk_count() == 2
    got = await store.chunks_for_document("d1")
    assert len(got) == 2
    assert got[0].chunk_index == 0
