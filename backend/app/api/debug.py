"""Debug / traceability endpoint: returns the last retrieval trace."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter

from app.models import RetrievalTrace

router = APIRouter()

_last_trace: Optional[RetrievalTrace] = None


def set_trace(trace: RetrievalTrace) -> None:
    global _last_trace
    _last_trace = trace


@router.get("/trace", response_model=Optional[RetrievalTrace])
async def get_trace():
    return _last_trace
