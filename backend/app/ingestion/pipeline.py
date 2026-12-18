"""Ingestion pipeline: parse → chunk → embed → index, with status events."""

from __future__ import annotations

import asyncio
from typing import AsyncGenerator, List

from app.config import get_settings
from app.ingestion.chunker import RecursiveChunker
from app.ingestion.parser import ParsedPage, parse
from app.models import Chunk, Document, DocumentStatus, IngestionEvent
from app.providers import get_embedding_provider
from app.store import get_store


class IngestionPipeline:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def run(
        self,
        doc_id: str,
        filename: str,
        content_type: str,
        data: bytes,
    ) -> AsyncGenerator[IngestionEvent, None]:
        store = get_store()
        embedder = get_embedding_provider()

        # Document record
        doc = Document(
            id=doc_id,
            filename=filename,
            content_type=content_type,
            size_bytes=len(data),
        )
        await store.add_document(doc)

        # --- 1. Parsing ---
        await store.update_document_status(doc_id, DocumentStatus.parsing)
        yield IngestionEvent(
            doc_id=doc_id,
            stage=DocumentStatus.parsing,
            message="Parsing document...",
            progress=0.10,
        )
        await asyncio.sleep(0)  # yield control
        pages: List[ParsedPage] = parse(data, content_type, filename)
        await store.update_document_status(
            doc_id, DocumentStatus.parsing, page_count=len(pages)
        )

        # --- 2. Chunking ---
        await store.update_document_status(doc_id, DocumentStatus.chunking)
        yield IngestionEvent(
            doc_id=doc_id,
            stage=DocumentStatus.chunking,
            message=f"Chunking {len(pages)} page(s)...",
            progress=0.40,
        )
        await asyncio.sleep(0)
        chunker = RecursiveChunker()
        chunks = chunker.chunk_pages(pages, doc_id, filename)
        if not chunks:
            await store.update_document_status(doc_id, DocumentStatus.indexed)
            yield IngestionEvent(
                doc_id=doc_id,
                stage=DocumentStatus.indexed,
                message="Indexed (no extractable text).",
                progress=1.0,
            )
            return

        # --- 3. Embedding ---
        await store.update_document_status(doc_id, DocumentStatus.embedding)
        yield IngestionEvent(
            doc_id=doc_id,
            stage=DocumentStatus.embedding,
            message=f"Embedding {len(chunks)} chunk(s)...",
            progress=0.70,
        )
        await asyncio.sleep(0)
        texts = [c.text for c in chunks]
        embeddings = await embedder.embed_many(texts)
        for chunk, emb in zip(chunks, embeddings):
            chunk.embedding = emb

        # --- 4. Indexing (dense + keyword) ---
        await store.add_chunks(chunks)
        await store.update_document_status(
            doc_id,
            DocumentStatus.indexed,
            chunk_count=len(chunks),
        )
        yield IngestionEvent(
            doc_id=doc_id,
            stage=DocumentStatus.indexed,
            message=f"Indexed {len(chunks)} chunk(s) (dense + keyword).",
            progress=1.0,
        )

    async def run_to_completion(
        self,
        doc_id: str,
        filename: str,
        content_type: str,
        data: bytes,
    ) -> List[IngestionEvent]:
        events: List[IngestionEvent] = []
        async for event in self.run(doc_id, filename, content_type, data):
            events.append(event)
        return events
