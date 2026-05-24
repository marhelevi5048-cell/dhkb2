from __future__ import annotations

import argparse
import asyncio

from sqlalchemy import func, select

from app.db.session import AsyncSessionLocal, engine
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.repositories.knowledge_repository import KnowledgeRepository
from app.services.hybrid_extraction_service import hybrid_extraction_service
from app.services.knowledge_extraction_service import knowledge_extraction_service

engine.echo = False


async def build_candidates(limit: int | None = None) -> None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Document)
            .join(DocumentChunk, DocumentChunk.document_id == Document.id)
            .where(Document.deleted_at.is_(None))
            .group_by(Document.id)
            .order_by(func.max(Document.updated_at).desc())
        )
        docs = list(result.scalars().all())
        if limit is not None:
            docs = docs[:limit]

    print(f"Building extraction candidates for {len(docs)} documents")
    total = 0
    for index, doc in enumerate(docs, start=1):
        async with AsyncSessionLocal() as db:
            repo = KnowledgeRepository(db)
            chunks_result = await db.execute(
                select(DocumentChunk)
                .where(DocumentChunk.document_id == doc.id)
                .order_by(DocumentChunk.chunk_index.asc())
            )
            chunk_rows = list(chunks_result.scalars().all())
            chunks = [
                {
                    "chunk_index": row.chunk_index,
                    "page_number": row.page_number,
                    "content": row.content or "",
                    "token_count": row.token_count,
                    "metadata": row.metadata_,
                }
                for row in chunk_rows
            ]
            chunk_id_map = {row.chunk_index: row.id for row in chunk_rows}

            await repo.clear_document_candidates(doc.id)
            mentions, relations = knowledge_extraction_service.extract_from_chunks(chunks)
            candidates = await hybrid_extraction_service.extract_candidates(
                chunks=chunks,
                rule_mentions=mentions,
                rule_relations=relations,
            )
            await repo.create_extraction_candidates(doc.id, candidates, chunk_id_map)
            await db.commit()
            total += len(candidates)
            print(f"[{index}/{len(docs)}] {doc.title} -> {len(candidates)} candidates", flush=True)

    print(f"Done. candidates={total}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build hybrid extraction candidates from existing chunks.")
    parser.add_argument("--limit", type=int, default=None)
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    await build_candidates(limit=args.limit)


if __name__ == "__main__":
    asyncio.run(main())
