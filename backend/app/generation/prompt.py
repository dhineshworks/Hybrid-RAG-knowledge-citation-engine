"""Grounded prompt construction for verifiable, cited answers."""

from __future__ import annotations

from typing import List

from app.models import Chunk, RetrievalCandidate


SYSTEM_PROMPT = """You are a precise research assistant answering strictly from the provided document context.

GROUNDING RULES:
1. Answer ONLY using information present in the retrieved context chunks below.
2. Cite every factual claim using inline citation markers [1], [2], ... that correspond to the numbered source chunks provided.
3. Use the exact citation numbers as given in the context — do not invent or renumber them.
4. If the context is insufficient to answer the question, say exactly: "I cannot find this in the provided documents." and do not hallucinate.
5. Do not claim to have read documents that were not provided.
6. Be concise and direct. Prioritize accuracy over completeness.

CONTEXT CHUNKS:
{context}

Answer the user's question using only the above context, with inline [n] citations."""


def build_context(chunks: List[RetrievalCandidate]) -> str:
    """Build a numbered context block for the system prompt."""
    lines: List[str] = []
    for i, c in enumerate(chunks, start=1):
        chunk = c.chunk
        header = chunk.section_header or ""
        page = f" (page {chunk.page_number})" if chunk.page_number else ""
        loc = f"[{i}] {chunk.filename}{page}" + (f" — {header}" if header else "")
        lines.append(f"{loc}\n{chunk.text}")
    return "\n\n".join(lines)


def build_messages(
    question: str,
    chunks: List[RetrievalCandidate],
    conversation_history: list | None = None,
) -> list:
    context = build_context(chunks)
    system = SYSTEM_PROMPT.format(context=context)
    messages: list = [{"role": "system", "content": system}]
    for m in (conversation_history or [])[-8:]:
        messages.append({"role": m.get("role", "user"), "content": m.get("content", "")})
    messages.append({"role": "user", "content": question})
    return messages
