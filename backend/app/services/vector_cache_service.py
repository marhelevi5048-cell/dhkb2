from __future__ import annotations

import asyncio
import time
import uuid
from dataclasses import dataclass
from typing import Any

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.local_vector_service import local_vector_service

try:
    import numpy as np
except Exception:  # pragma: no cover - optional runtime acceleration
    np = None  # type: ignore[assignment]


@dataclass(frozen=True)
class CachedDocument:
    id: uuid.UUID
    title: str
    authors: list
    publication_year: int | None
    source: str | None


@dataclass(frozen=True)
class CachedChunk:
    id: uuid.UUID
    document_id: uuid.UUID
    chunk_index: int
    page_number: int | None
    section_title: str | None
    content: str | None
    token_count: int | None
    metadata_: dict[str, Any]


class VectorChunkCacheService:
    """In-memory dense-vector cache for local RAG retrieval.

    PostgreSQL JSONB is convenient for storage, but scanning 10k+ JSON vectors
    for every recommendation is slow. This cache keeps dense vectors in one
    float32 matrix and uses vectorized dot products for top-k retrieval.
    """

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._matrix = None
        self._records: list[tuple[CachedDocument, CachedChunk]] = []
        self._version: str | None = None
        self._loaded_at: float | None = None

    @property
    def is_ready(self) -> bool:
        return bool(np is not None and self._matrix is not None and self._records)

    async def search(
        self,
        db: AsyncSession,
        query_vector: dict[str, Any],
        *,
        limit: int = 500,
    ) -> list[tuple[CachedDocument, CachedChunk, float]]:
        query_dense = query_vector.get("dense") or {}
        if not self._can_search(query_dense):
            return []

        await self.ensure_loaded(db, version=query_dense["version"])
        if not self.is_ready:
            return []

        query_values = np.asarray(query_dense["values"], dtype=np.float32)  # type: ignore[union-attr]
        scores = self._matrix @ query_values  # type: ignore[operator]
        if scores.size == 0:
            return []

        top_limit = min(limit, int(scores.size))
        if top_limit <= 0:
            return []

        if top_limit < scores.size:
            indices = np.argpartition(scores, -top_limit)[-top_limit:]  # type: ignore[union-attr]
            indices = indices[np.argsort(scores[indices])[::-1]]
        else:
            indices = np.argsort(scores)[::-1]  # type: ignore[union-attr]

        hits: list[tuple[CachedDocument, CachedChunk, float]] = []
        for index in indices:
            score = float(scores[index])
            if score <= 0:
                continue
            document, chunk = self._records[int(index)]
            hits.append((document, chunk, score))
        return hits

    async def ensure_loaded(self, db: AsyncSession, *, version: str) -> None:
        if self.is_ready and self._version == version:
            return

        async with self._lock:
            if self.is_ready and self._version == version:
                return
            await self._load(db, version=version)

    async def _load(self, db: AsyncSession, *, version: str) -> None:
        if np is None:
            logger.warning("numpy 不可用，跳过内存向量缓存")
            return

        started = time.perf_counter()
        result = await db.execute(
            select(
                Document.id,
                Document.title,
                Document.authors,
                Document.publication_year,
                Document.source,
                DocumentChunk.id,
                DocumentChunk.document_id,
                DocumentChunk.chunk_index,
                DocumentChunk.page_number,
                DocumentChunk.section_title,
                DocumentChunk.content,
                DocumentChunk.token_count,
                DocumentChunk.metadata_,
            )
            .join(DocumentChunk, DocumentChunk.document_id == Document.id)
            .where(Document.deleted_at.is_(None), DocumentChunk.content.is_not(None))
        )

        vectors: list[Any] = []
        records: list[tuple[CachedDocument, CachedChunk]] = []
        dimensions: int | None = None

        for row in result.all():
            metadata = row[12] or {}
            dense_vector = metadata.get(local_vector_service.DENSE_METADATA_KEY) or {}
            values = dense_vector.get("values") or []
            if dense_vector.get("version") != version or not values:
                continue
            if dimensions is None:
                dimensions = len(values)
            if len(values) != dimensions:
                continue

            vectors.append(values)
            document = CachedDocument(
                id=row[0],
                title=row[1],
                authors=row[2] or [],
                publication_year=row[3],
                source=row[4],
            )
            chunk = CachedChunk(
                id=row[5],
                document_id=row[6],
                chunk_index=row[7],
                page_number=row[8],
                section_title=row[9],
                content=row[10],
                token_count=row[11],
                metadata_={},
            )
            records.append((document, chunk))

        if not vectors:
            self._matrix = None
            self._records = []
            self._version = None
            logger.warning("没有可加载的 dense 向量缓存")
            return

        matrix = np.asarray(vectors, dtype=np.float32)  # type: ignore[union-attr]
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)  # type: ignore[union-attr]
        matrix = matrix / np.maximum(norms, 1e-12)  # type: ignore[union-attr]
        self._matrix = matrix
        self._records = records
        self._version = version
        self._loaded_at = time.time()

        elapsed = time.perf_counter() - started
        logger.info(f"内存向量缓存加载完成：{len(records)} chunks, dim={dimensions}, {elapsed:.2f}s")

    def _can_search(self, query_dense: dict[str, Any]) -> bool:
        return bool(
            np is not None
            and query_dense
            and query_dense.get("version")
            and isinstance(query_dense.get("values"), list)
            and query_dense.get("values")
        )


vector_chunk_cache_service = VectorChunkCacheService()
