from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone

from sqlalchemy import delete, select

from app.db.session import AsyncSessionLocal, engine
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.document_entity_mention import DocumentEntityMention
from app.models.extraction_candidate import ExtractionCandidate
from app.models.knowledge_entity import KnowledgeEntity
from app.models.knowledge_relation import KnowledgeRelation
from app.repositories.document_repository import DocumentRepository
from app.services.parsing_service import parsing_service

engine.echo = False


async def reset_graph() -> None:
    async with AsyncSessionLocal() as db:
        await db.execute(delete(ExtractionCandidate))
        await db.execute(delete(KnowledgeRelation))
        await db.execute(delete(DocumentEntityMention))
        await db.execute(delete(DocumentChunk))
        await db.execute(delete(KnowledgeEntity))
        await db.commit()


async def rebuild(limit: int | None = None, reset: bool = False) -> None:
    if reset:
        print("Resetting existing knowledge graph...")
        await reset_graph()

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Document)
            .where(Document.deleted_at.is_(None), Document.file_id.is_not(None))
            .order_by(Document.created_at.asc())
        )
        docs = list(result.scalars().all())
        if limit is not None:
            docs = docs[:limit]

    print(f"Rebuilding graph for {len(docs)} documents")
    success = 0
    failed = 0

    for index, doc in enumerate(docs, start=1):
        async with AsyncSessionLocal() as db:
            repo = DocumentRepository(db)
            current = await repo.get_by_id(doc.id)
            if not current:
                continue
            task = await repo.create_parsing_task(document_id=current.id, task_type="knowledge_rebuild")
            task = await repo.update_parsing_task(
                task,
                status="running",
                progress=10,
                message="正在按新本体重建知识图谱",
                started_at=datetime.now(timezone.utc),
            )
            await repo.update(current, status="parsing")
            await db.commit()

            print(f"[{index}/{len(docs)}] {current.original_filename}", flush=True)
            try:
                await parsing_service._run_parse_pipeline(db, repo, task.id, current.id)
                success += 1
                print("    -> rebuilt", flush=True)
            except Exception as exc:
                failed += 1
                await db.rollback()
                task = await repo.get_parsing_task(task.id)
                current = await repo.get_by_id(doc.id)
                if task:
                    await repo.update_parsing_task(
                        task,
                        status="failed",
                        progress=100,
                        message="知识图谱重建失败",
                        error_message=str(exc),
                        finished_at=datetime.now(timezone.utc),
                    )
                if current:
                    await repo.update(current, status="parse_failed")
                await db.commit()
                print(f"    -> failed: {exc}", flush=True)

    print(f"Done. success={success}, failed={failed}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rebuild chunks, mentions and relations with the current ontology.")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--reset", action="store_true", help="Delete the existing knowledge graph first.")
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    await rebuild(limit=args.limit, reset=args.reset)


if __name__ == "__main__":
    asyncio.run(main())
