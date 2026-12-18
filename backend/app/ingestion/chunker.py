"""Recursive / semantic chunking.

Splits parsed pages into chunks of a target size with overlap, preferring to
break on paragraph, sentence, and clause boundaries. Each chunk carries
metadata: doc_id, filename, page_number, section_header, chunk_index.
"""

from __future__ import annotations

import re
from typing import List

from app.config import get_settings
from app.ingestion.parser import ParsedPage
from app.models import Chunk

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
_PARAGRAPH_SPLIT = re.compile(r"\n\s*\n")
_WHITESPACE = re.compile(r"\s+")


def _clean(text: str) -> str:
    return _WHITESPACE.sub(" ", text).strip()


def _split_paragraphs(text: str) -> List[str]:
    return [p.strip() for p in _PARAGRAPH_SPLIT.split(text) if p.strip()]


def _split_sentences(text: str) -> List[str]:
    return [s.strip() for s in _SENTENCE_SPLIT.split(text) if s.strip()]


def _len(text: str) -> int:
    return len(_clean(text))


class RecursiveChunker:
    def __init__(self, chunk_size: int | None = None, chunk_overlap: int | None = None) -> None:
        settings = get_settings()
        self.chunk_size = chunk_size if chunk_size is not None else settings.chunk_size
        self.chunk_overlap = chunk_overlap if chunk_overlap is not None else settings.chunk_overlap

    def chunk_pages(
        self, pages: List[ParsedPage], doc_id: str, filename: str
    ) -> List[Chunk]:
        chunks: List[Chunk] = []
        index = 0
        for page in pages:
            text = _clean(page.text)
            if not text:
                continue
            page_chunks = self._recursive_split(text)
            for pc in page_chunks:
                chunks.append(
                    Chunk(
                        doc_id=doc_id,
                        filename=filename,
                        page_number=page.page_number,
                        section_header=page.section_header,
                        chunk_index=index,
                        text=pc,
                    )
                )
                index += 1
        return chunks

    def _recursive_split(self, text: str) -> List[str]:
        """Split text into chunks <= chunk_size, trying paragraph > sentence > word."""
        if _len(text) <= self.chunk_size:
            return [text]

        # Try paragraph boundaries first.
        paras = _split_paragraphs(text)
        if len(paras) > 1:
            return self._split_with_separators(text, "\n\n")

        # Try sentence boundaries.
        sents = _split_sentences(text)
        if len(sents) > 1:
            return self._split_with_separators(text, " ")

        # Fallback: hard character split with overlap.
        return self._hard_split(text)

    def _split_with_separators(self, text: str, separator: str) -> List[str]:
        parts = text.split(separator)
        chunks: List[str] = []
        current = ""
        for part in parts:
            candidate = (current + separator + part) if current else part
            if _len(candidate) > self.chunk_size and current:
                chunks.append(current)
                current = part
            else:
                current = candidate
        if current:
            chunks.append(current)
        # Merge tiny chunks and apply overlap.
        return self._post_process(chunks)

    def _hard_split(self, text: str) -> List[str]:
        chunks: List[str] = []
        start = 0
        n = len(text)
        while start < n:
            end = min(start + self.chunk_size, n)
            chunks.append(text[start:end])
            start = end - self.chunk_overlap if end < n else n
            if start < 0:
                start = 0
        return chunks

    def _post_process(self, chunks: List[str]) -> List[str]:
        # Merge chunks that are too small, then apply overlap between neighbors.
        merged: List[str] = []
        for c in chunks:
            if merged and _len(merged[-1]) + _len(c) <= self.chunk_size:
                merged[-1] = (merged[-1] + " " + c).strip()
            else:
                merged.append(c)
        result: List[str] = []
        for i, c in enumerate(merged):
            if i > 0 and merged[i - 1]:
                prev_tail = merged[i - 1][-self.chunk_overlap:]
                c = prev_tail + " " + c
            result.append(c.strip())
        return [r for r in result if r]
