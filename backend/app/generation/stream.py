"""SSE streaming helpers for the chat endpoint."""

from __future__ import annotations

import json
from typing import Any, AsyncGenerator, Optional

from app.models import ChatResponse, Citation, RetrievalTrace


def sse_event(event: str, data: Any) -> str:
    """Format a single SSE message."""
    payload = json.dumps(data, default=str)
    return f"event: {event}\ndata: {payload}\n\n"


def sse_chunk(text: str) -> str:
    return sse_event("delta", {"text": text})


def sse_citations(citations: list) -> str:
    return sse_event("citations", {"citations": citations})


def sse_trace(trace: RetrievalTrace) -> str:
    return sse_event("trace", {"trace": trace.model_dump()})


def sse_done(response: ChatResponse) -> str:
    return sse_event("done", {"response": response.model_dump()})


def sse_error(message: str, code: str = "stream_error") -> str:
    return sse_event("error", {"error": True, "code": code, "message": message})
