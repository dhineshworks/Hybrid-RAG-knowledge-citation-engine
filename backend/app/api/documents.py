"""Document management and ingestion API."""

from __future__ import annotations

import os
import re
import uuid
from typing import List

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse

from app.config import get_settings
from app.errors import ValidationError, IngestionError
from app.ingestion.pipeline import IngestionPipeline
from app.models import Document, DocumentStatus, IngestionEvent
from app.store import get_store

router = APIRouter()

settings = get_settings()

_ALLOWED = {e.strip().lower() for e in settings.allowed_extensions.split(",") if e.strip()}
_MAX_BYTES = settings.max_file_size_mb * 1024 * 1024
_UNSAFE = re.compile(r"[^A-Za-z0-9._-]")
_MAX_NAME = 120


def _sanitize_filename(name: str) -> str:
    base = os.path.basename(name)
    base = _UNSAFE.sub("_", base).strip("._") or "upload"
    return base[:_MAX_NAME]


def _validate_file(file: UploadFile) -> str:
    filename = _sanitize_filename(file.filename or "upload")
    ext = os.path.splitext(filename)[1].lower()
    if ext not in _ALLOWED:
        raise ValidationError(
            f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(_ALLOWED))}",
            payload={"filename": filename, "allowed": sorted(_ALLOWED)},
        )
    return filename


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(file: UploadFile = File(...)):
    """Upload and ingest a document (PDF, Markdown, TXT)."""
    filename = _validate_file(file)

    # Size check (stream read with cap).
    data = await file.read()
    if len(data) > _MAX_BYTES:
        raise ValidationError(
            f"File exceeds {settings.max_file_size_mb} MB limit.",
            payload={"filename": filename, "size_bytes": len(data)},
        )
    if not data:
        raise ValidationError("Empty file.", payload={"filename": filename})

    doc_id = str(uuid.uuid4())
    content_type = file.content_type or "application/octet-stream"

    pipeline = IngestionPipeline()

    async def event_stream():
        try:
            async for event in pipeline.run(doc_id, filename, content_type, data):
                yield _sse(event)
        except Exception as exc:  # pragma: no cover - defensive
            try:
                await get_store().update_document_status(doc_id, DocumentStatus.failed, error_message=str(exc))
            except Exception:
                pass
            yield _sse({"error": True, "message": str(exc), "doc_id": doc_id})

    return StreamingResponse(event_stream(), media_type="text/event-stream")


def _sse(obj) -> str:
    import json

    if hasattr(obj, "model_dump"):
        payload = obj.model_dump()
    else:
        payload = obj
    return f"data: {json.dumps(payload, default=str)}\n\n"


@router.get("", response_model=List[Document])
async def list_documents():
    store = get_store()
    return await store.list_documents()


@router.get("/{doc_id}", response_model=Document)
async def get_document(doc_id: str):
    store = get_store()
    doc = await store.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.get("/{doc_id}/chunks")
async def list_chunks(doc_id: str):
    store = get_store()
    doc = await store.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    chunks = await store.chunks_for_document(doc_id)
    return [
        {
            "id": c.id,
            "chunk_index": c.chunk_index,
            "page_number": c.page_number,
            "section_header": c.section_header,
            "text": c.text,
        }
        for c in chunks
    ]


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(doc_id: str):
    store = get_store()
    doc = await store.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    await store.delete_document(doc_id)
    return None
