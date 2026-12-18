"""Chat API: hybrid retrieval + grounded streaming answer with citations."""

from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.config import get_settings
from app.generation.citations import build_citations
from app.generation.prompt import build_messages
from app.generation.stream import sse_citations, sse_chunk, sse_done, sse_error
from app.models import ChatRequest, ChatResponse
from app.providers import get_llm_provider
from app.api.debug import set_trace
from app.retrieval.pipeline import HybridRetriever

router = APIRouter()
settings = get_settings()
_retriever = HybridRetriever()
_llm = get_llm_provider()


def _conversation_history(conversation_id: Optional[str]) -> List[dict]:
    # Stateless demo: history is passed by the client in ChatRequest.message context.
    # In production, load from a conversation store keyed by conversation_id.
    return []


@router.post("")
async def chat(req: ChatRequest):
    """Stream a grounded, cited answer via SSE.

    Event stream:
      - event: delta   { text }       (repeated, LLM tokens)
      - event: citations { citations }  (resolved source chunks)
      - event: trace   { trace }      (debug retrieval trace, if requested)
      - event: done    { response }   (final ChatResponse)
    """
    conversation_id = req.conversation_id or str(uuid.uuid4())

    try:
        trace = await _retriever.retrieve(
            req.message,
            conversation_history=_conversation_history(conversation_id),
            top_k=req.top_k,
        )
        set_trace(trace)
    except Exception as exc:  # pragma: no cover - defensive
        return StreamingResponse(
            _error_stream(str(exc)), media_type="text/event-stream"
        )

    chunks = trace.candidates
    messages = build_messages(req.message, chunks)

    async def event_stream():
        answer_parts: List[str] = []
        try:
            async for delta in _llm.stream_chat(messages, temperature=0.2):
                answer_parts.append(delta)
                yield sse_chunk(delta)
        except Exception as exc:  # pragma: no cover - defensive
            yield sse_error(str(exc))
            return

        answer = "".join(answer_parts)
        citations = build_citations(answer, chunks)

        response = ChatResponse(
            conversation_id=conversation_id,
            answer=answer,
            citations=citations,
            trace=trace if req.include_debug else None,
        )
        yield sse_citations([c.model_dump() for c in citations])
        yield sse_done(response)

    return StreamingResponse(event_stream(), media_type="text/event-stream")


async def _error_stream(message: str):
    yield sse_error(message)
