"""Shared data models for the CiteFlow AI RAG pipeline."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class DocumentStatus(str, Enum):
    uploaded = "uploaded"
    parsing = "parsing"
    chunking = "chunking"
    embedding = "embedding"
    indexed = "indexed"
    failed = "failed"


class ChunkSource(str, Enum):
    dense = "dense"
    keyword = "keyword"


class Chunk(BaseModel):
    """A single indexed document chunk with dense + sparse representation."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    doc_id: str
    filename: str
    page_number: Optional[int] = None
    section_header: Optional[str] = None
    chunk_index: int
    text: str
    embedding: Optional[List[float]] = None
    # Sparse/keyword representation: token -> term frequency
    tokens: Dict[str, int] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Document(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    filename: str
    content_type: str
    size_bytes: int
    status: DocumentStatus = DocumentStatus.uploaded
    page_count: Optional[int] = None
    chunk_count: int = 0
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class IngestionEvent(BaseModel):
    doc_id: str
    stage: DocumentStatus
    message: str
    progress: float = 0.0  # 0.0 - 1.0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# --------------------------------------------------------------------------- retrieval

class RetrievalCandidate(BaseModel):
    chunk: Chunk
    dense_score: Optional[float] = None
    keyword_score: Optional[float] = None
    rrf_score: Optional[float] = None
    rerank_score: Optional[float] = None
    sources: List[ChunkSource] = Field(default_factory=list)
    rank: int = 0
    latency_ms: Dict[str, float] = Field(default_factory=dict)


class RetrievalTrace(BaseModel):
    """End-to-end debug trace for a single query (exposed via /debug)."""

    query: str
    rewritten_query: Optional[str] = None
    rewrite_latency_ms: float = 0.0
    dense_latency_ms: float = 0.0
    keyword_latency_ms: float = 0.0
    rrf_latency_ms: float = 0.0
    rerank_latency_ms: float = 0.0
    total_latency_ms: float = 0.0
    dense_results: int = 0
    keyword_results: int = 0
    fused_results: int = 0
    final_results: int = 0
    candidates: List[RetrievalCandidate] = Field(default_factory=list)


# --------------------------------------------------------------------------- generation / chat

class ChatMessage(BaseModel):
    role: str  # "user" | "assistant" | "system"
    content: str


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    top_k: Optional[int] = None
    include_debug: bool = False


class Citation(BaseModel):
    index: int  # 1-based, matches [n] in the answer text
    chunk_id: str
    doc_id: str
    filename: str
    page_number: Optional[int] = None
    section_header: Optional[str] = None
    chunk_index: int
    text: str
    score: Optional[float] = None


class ChatResponse(BaseModel):
    conversation_id: str
    answer: str
    citations: List[Citation] = Field(default_factory=list)
    trace: Optional[RetrievalTrace] = None
    latency_ms: float = 0.0


# --------------------------------------------------------------------------- evaluation

class EvalCase(BaseModel):
    id: str
    question: str
    ground_truth: Optional[str] = None


class EvalResult(BaseModel):
    case_id: str
    question: str
    answer: str
    faithfulness: Optional[float] = None  # 0-1
    answer_relevance: Optional[float] = None  # 0-1
    context_precision: Optional[float] = None  # 0-1
    latency_ms: float = 0.0
    retrieved_count: int = 0


class EvalSummary(BaseModel):
    total_cases: int
    avg_faithfulness: Optional[float] = None
    avg_answer_relevance: Optional[float] = None
    avg_context_precision: Optional[float] = None
    avg_latency_ms: float = 0.0
    results: List[EvalResult] = Field(default_factory=list)
