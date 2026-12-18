"""Abstract hybrid store interface.

Implementations must support both dense (vector) and sparse (keyword) search
over the same chunk set, satisfying the dual-indexing requirement.
"""

from __future__ import annotations

import abc
from typing import Any, Dict, List, Optional, Tuple

from app.models import Chunk, Document, DocumentStatus


class VectorStore(metaclass=abc.ABCMeta):
    @abc.abstractmethod
    async def add_document(self, document: Document) -> None:
        ...

    @abc.abstractmethod
    async def get_document(self, doc_id: str) -> Optional[Document]:
        ...

    @abc.abstractmethod
    async def list_documents(self) -> List[Document]:
        ...

    @abc.abstractmethod
    async def update_document_status(
        self, doc_id: str, status: DocumentStatus, **fields
    ) -> None:
        ...

    @abc.abstractmethod
    async def delete_document(self, doc_id: str) -> None:
        ...

    @abc.abstractmethod
    async def add_chunk(self, chunk: Chunk) -> None:
        ...

    @abc.abstractmethod
    async def add_chunks(self, chunks: List[Chunk]) -> None:
        ...

    @abc.abstractmethod
    async def get_chunk(self, chunk_id: str) -> Optional[Chunk]:
        ...

    @abc.abstractmethod
    async def delete_chunk(self, chunk_id: str) -> None:
        ...

    @abc.abstractmethod
    async def chunks_for_document(self, doc_id: str) -> List[Chunk]:
        ...

    @abc.abstractmethod
    async def chunk_count(self) -> int:
        ...

    @abc.abstractmethod
    async def dense_search(
        self, query_embedding: List[float], top_k: int
    ) -> List[Tuple[Chunk, float]]:
        ...

    @abc.abstractmethod
    async def keyword_search(
        self, query: str, top_k: int
    ) -> List[Tuple[Chunk, float]]:
        ...
