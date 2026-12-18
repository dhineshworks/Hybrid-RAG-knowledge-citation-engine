"""PostgreSQL + pgvector store (production path).

Requires the `psycopg` package and a PostgreSQL database with the pgvector
extension enabled. Only imported when `USE_IN_MEMORY_STORE=false`; the module
degrades gracefully if the driver is absent so local dev/tests keep working.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple

from app.config import get_settings
from app.models import Chunk, Document, DocumentStatus
from app.store.base import VectorStore

try:  # pragma: no cover - optional production dependency
    import psycopg
    from psycopg.rows import dict_row
except Exception:  # pragma: no cover
    psycopg = None  # type: ignore[assignment]


class PgVectorStore(VectorStore):
    def __init__(self) -> None:
        self.settings = get_settings()
        if psycopg is None:
            raise ImportError(
                "psycopg is required for the pgvector store. Install it or set "
                "USE_IN_MEMORY_STORE=true for the in-memory fallback."
            )
        self._conn = None

    async def _connect(self):
        if self._conn is None:
            self._conn = await psycopg.AsyncConnection.connect(
                self.settings.database_url, autocommit=True
            )
            self._conn.row_factory = dict_row
            await self._ensure_schema()
        return self._conn

    async def _ensure_schema(self) -> None:
        conn = await self._connect()
        async with conn.cursor() as cur:
            await cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
            await cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    content_type TEXT NOT NULL,
                    size_bytes BIGINT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'uploaded',
                    page_count INTEGER,
                    chunk_count INTEGER NOT NULL DEFAULT 0,
                    error_message TEXT,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )
            await cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS chunks (
                    id TEXT PRIMARY KEY,
                    doc_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                    filename TEXT NOT NULL,
                    page_number INTEGER,
                    section_header TEXT,
                    chunk_index INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    embedding vector({self.settings.embedding_dimension}),
                    tokens JSONB NOT NULL DEFAULT '{{}}'::jsonb,
                    metadata JSONB NOT NULL DEFAULT '{{}}'::jsonb,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )
            await cur.execute(
                "CREATE INDEX IF NOT EXISTS idx_chunks_doc_id ON chunks(doc_id)"
            )
            await cur.execute(
                "CREATE INDEX IF NOT EXISTS idx_chunks_embedding ON chunks "
                "USING hnsw (embedding vector_cosine_ops)"
            )
            await cur.execute(
                "CREATE INDEX IF NOT EXISTS idx_chunks_tokens_gin ON chunks "
                "USING gin (tokens)"
            )

    # -- Document API -------------------------------------------------------
    async def add_document(self, document: Document) -> None:
        conn = await self._connect()
        async with conn.cursor() as cur:
            await cur.execute(
                """
                INSERT INTO documents (id, filename, content_type, size_bytes, status,
                                       page_count, chunk_count, error_message, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    filename = EXCLUDED.filename,
                    status = EXCLUDED.status,
                    updated_at = NOW()
                """,
                (
                    document.id,
                    document.filename,
                    document.content_type,
                    document.size_bytes,
                    document.status.value,
                    document.page_count,
                    document.chunk_count,
                    document.error_message,
                    document.created_at.isoformat(),
                    document.updated_at.isoformat(),
                ),
            )

    async def get_document(self, doc_id: str) -> Optional[Document]:
        conn = await self._connect()
        async with conn.cursor() as cur:
            await cur.execute("SELECT * FROM documents WHERE id = %s", (doc_id,))
            row = await cur.fetchone()
        return self._row_to_document(row) if row else None

    async def list_documents(self) -> List[Document]:
        conn = await self._connect()
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT * FROM documents ORDER BY created_at DESC"
            )
            rows = await cur.fetchall()
        return [self._row_to_document(r) for r in rows]

    async def update_document_status(
        self, doc_id: str, status: DocumentStatus, **fields
    ) -> None:
        conn = await self._connect()
        sets = ["status = %s", "updated_at = NOW()"]
        params: List[Any] = [status.value]
        for k, v in fields.items():
            sets.append(f"{k} = %s")
            params.append(v)
        params.append(doc_id)
        async with conn.cursor() as cur:
            await cur.execute(
                f"UPDATE documents SET {', '.join(sets)} WHERE id = %s", params
            )

    async def delete_document(self, doc_id: str) -> None:
        conn = await self._connect()
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM documents WHERE id = %s", (doc_id,))

    # -- Chunk API ----------------------------------------------------------
    async def add_chunk(self, chunk: Chunk) -> None:
        conn = await self._connect()
        async with conn.cursor() as cur:
            await cur.execute(
                """
                INSERT INTO chunks (id, doc_id, filename, page_number, section_header,
                                    chunk_index, text, embedding, tokens, metadata, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    text = EXCLUDED.text,
                    embedding = EXCLUDED.embedding,
                    tokens = EXCLUDED.tokens
                """,
                (
                    chunk.id,
                    chunk.doc_id,
                    chunk.filename,
                    chunk.page_number,
                    chunk.section_header,
                    chunk.chunk_index,
                    chunk.text,
                    self._format_embedding(chunk.embedding),
                    json.dumps(chunk.tokens),
                    json.dumps(chunk.metadata),
                    chunk.created_at.isoformat(),
                ),
            )

    async def add_chunks(self, chunks: List[Chunk]) -> None:
        for c in chunks:
            await self.add_chunk(c)

    async def get_chunk(self, chunk_id: str) -> Optional[Chunk]:
        conn = await self._connect()
        async with conn.cursor() as cur:
            await cur.execute("SELECT * FROM chunks WHERE id = %s", (chunk_id,))
            row = await cur.fetchone()
        return self._row_to_chunk(row) if row else None

    async def delete_chunk(self, chunk_id: str) -> None:
        conn = await self._connect()
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM chunks WHERE id = %s", (chunk_id,))

    async def chunks_for_document(self, doc_id: str) -> List[Chunk]:
        conn = await self._connect()
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT * FROM chunks WHERE doc_id = %s ORDER BY chunk_index",
                (doc_id,),
            )
            rows = await cur.fetchall()
        return [self._row_to_chunk(r) for r in rows]

    async def chunk_count(self) -> int:
        conn = await self._connect()
        async with conn.cursor() as cur:
            await cur.execute("SELECT COUNT(*) AS c FROM chunks")
            row = await cur.fetchone()
        return int(row["c"]) if row else 0

    # -- Search API ---------------------------------------------------------
    async def dense_search(
        self, query_embedding: List[float], top_k: int
    ) -> List[Tuple[Chunk, float]]:
        conn = await self._connect()
        emb = self._format_embedding(query_embedding)
        async with conn.cursor() as cur:
            await cur.execute(
                """
                SELECT *, 1 - (embedding <=> %s::vector) AS similarity
                FROM chunks
                WHERE embedding IS NOT NULL
                ORDER BY embedding <=> %s::vector
                LIMIT %s
                """,
                (emb, emb, top_k),
            )
            rows = await cur.fetchall()
        return [(self._row_to_chunk(r), float(r["similarity"])) for r in rows]

    async def keyword_search(
        self, query: str, top_k: int
    ) -> List[Tuple[Chunk, float]]:
        conn = await self._connect()
        async with conn.cursor() as cur:
            await cur.execute(
                """
                SELECT *, ts_rank_cd(to_tsvector('english', text), plainto_tsquery(%s)) AS rank
                FROM chunks
                WHERE to_tsvector('english', text) @@ plainto_tsquery(%s)
                ORDER BY rank DESC
                LIMIT %s
                """,
                (query, query, top_k),
            )
            rows = await cur.fetchall()
        return [(self._row_to_chunk(r), float(r["rank"])) for r in rows]

    # -- Helpers ------------------------------------------------------------
    @staticmethod
    def _format_embedding(embedding: Optional[List[float]]) -> Optional[str]:
        if embedding is None:
            return None
        return "[" + ",".join(f"{x:.8f}" for x in embedding) + "]"

    @staticmethod
    def _row_to_document(row: Dict[str, Any]) -> Document:
        return Document(
            id=row["id"],
            filename=row["filename"],
            content_type=row["content_type"],
            size_bytes=int(row["size_bytes"]),
            status=DocumentStatus(row["status"]),
            page_count=row["page_count"],
            chunk_count=int(row["chunk_count"] or 0),
            error_message=row["error_message"],
        )

    @staticmethod
    def _row_to_chunk(row: Dict[str, Any]) -> Chunk:
        emb = row["embedding"]
        if isinstance(emb, str):
            emb = [float(x) for x in emb.strip("[]").split(",")] if emb else None
        tokens = row["tokens"]
        if isinstance(tokens, str):
            tokens = json.loads(tokens)
        metadata = row["metadata"]
        if isinstance(metadata, str):
            metadata = json.loads(metadata)
        return Chunk(
            id=row["id"],
            doc_id=row["doc_id"],
            filename=row["filename"],
            page_number=row["page_number"],
            section_header=row["section_header"],
            chunk_index=int(row["chunk_index"]),
            text=row["text"],
            embedding=emb,
            tokens=tokens or {},
            metadata=metadata or {},
        )
