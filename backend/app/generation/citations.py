"""Citation parsing and mapping from streamed LLM output to source chunks."""

from __future__ import annotations

import re
from typing import List, Optional

from app.models import Citation, Chunk, RetrievalCandidate

_CITATION_RE = re.compile(r"\[(\d+)\]")


def extract_citation_indices(text: str) -> List[int]:
    """Return the sorted, unique citation indices referenced in the answer text."""
    indices = [int(m.group(1)) for m in _CITATION_RE.finditer(text)]
    return sorted(set(indices))


def build_citations(
    answer_text: str,
    chunks: List[RetrievalCandidate],
) -> List[Citation]:
    """Map referenced [n] markers to their source chunks.

    Only citations that resolve to an actual chunk are included, preserving
    the order in which they first appear in the answer.
    """
    indices = extract_citation_indices(answer_text)
    by_index = {i + 1: c for i, c in enumerate(chunks)}
    citations: List[Citation] = []
    seen = set()
    for idx in indices:
        if idx in seen or idx not in by_index:
            continue
        seen.add(idx)
        c = by_index[idx]
        chunk = c.chunk
        citations.append(
            Citation(
                index=idx,
                chunk_id=chunk.id,
                doc_id=chunk.doc_id,
                filename=chunk.filename,
                page_number=chunk.page_number,
                section_header=chunk.section_header,
                chunk_index=chunk.chunk_index,
                text=chunk.text,
                score=c.rerank_score,
            )
        )
    return citations


def highlight_citations(text: str) -> str:
    """Wrap [n] markers in a span for frontend styling (optional server-side)."""
    return _CITATION_RE.sub(r'<span class="cite">[\1]</span>', text)
