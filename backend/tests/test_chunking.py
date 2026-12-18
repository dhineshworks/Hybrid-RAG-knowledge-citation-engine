"""Unit tests for the recursive chunker."""

import pytest

from app.ingestion.chunker import RecursiveChunker
from app.ingestion.parser import ParsedPage
from app.models import Chunk


def make_pages():
    return [
        ParsedPage(page_number=1, text="Alpha beta gamma. " * 200, section_header="Intro"),
        ParsedPage(page_number=2, text="Delta epsilon zeta. " * 150, section_header="Body"),
    ]


def test_chunk_metadata_preserved():
    chunker = RecursiveChunker(chunk_size=200, chunk_overlap=40)
    chunks = chunker.chunk_pages(make_pages(), "doc1", "test.pdf")
    assert len(chunks) > 1
    for i, c in enumerate(chunks):
        assert isinstance(c, Chunk)
        assert c.doc_id == "doc1"
        assert c.filename == "test.pdf"
        assert c.chunk_index == i
        assert c.page_number in (1, 2)
        assert c.section_header in ("Intro", "Body")
        assert c.text.strip()


def test_chunk_size_respected():
    chunker = RecursiveChunker(chunk_size=100, chunk_overlap=20)
    pages = [ParsedPage(page_number=1, text="word " * 500)]
    chunks = chunker.chunk_pages(pages, "doc1", "t.txt")
    for c in chunks:
        assert len(c.text) <= chunker.chunk_size + 60  # small tolerance for overlap tail


def test_overlap_present():
    chunker = RecursiveChunker(chunk_size=120, chunk_overlap=30)
    pages = [ParsedPage(page_number=1, text="alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau upsilon phi chi psi omega. " * 5)]
    chunks = chunker.chunk_pages(pages, "doc1", "t.txt")
    assert len(chunks) >= 2
    # Adjacent chunks should share overlap text.
    tail = chunks[0].text[-chunker.chunk_overlap:]
    assert any(tail.split()[-1] in c.text for c in chunks[1:])


def test_empty_text_yields_no_chunks():
    chunker = RecursiveChunker()
    pages = [ParsedPage(page_number=1, text="   ")]
    chunks = chunker.chunk_pages(pages, "doc1", "t.txt")
    assert chunks == []
