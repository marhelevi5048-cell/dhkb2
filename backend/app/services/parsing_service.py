from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import HTTPException
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.file_repository import FileRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.knowledge_repository import KnowledgeRepository
from app.schemas.parsing_task import ParsingTaskRead
from app.services.chunking_service import chunking_service
from app.services.hybrid_extraction_service import hybrid_extraction_service
from app.services.knowledge_extraction_service import knowledge_extraction_service
from app.services.minio_service import minio_service
from app.services.text_extraction_service import text_extraction_service


class ParsingService:
    async def trigger_parse(
        self, db: AsyncSession, document_id: uuid.UUID
    ) -> ParsingTaskRead:
        repo = DocumentRepository(db)
        doc = await repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(status_code=404, detail="文献不存在")

        if doc.status not in ("uploaded", "parse_failed"):
            raise HTTPException(
                status_code=400,
                detail=f"当前状态 [{doc.status}] 不可触发解析，需为 uploaded 或 parse_failed",
            )

        existing_tasks = await repo.get_parsing_tasks(document_id)
        pending_task = next((t for t in existing_tasks if t.status == "pending"), None)

        if pending_task:
            task = pending_task
        else:
            task = await repo.create_parsing_task(document_id=document_id, task_type="parse_text")

        task = await repo.update_parsing_task(
            task,
            status="running",
            started_at=datetime.now(timezone.utc),
            message="正在读取文件",
            progress=10,
        )
        doc = await repo.update(doc, status="parsing")
        await db.commit()

        task_id = task.id
        try:
            await self._run_parse_pipeline(db, repo, task_id, document_id)
        except Exception as exc:
            await db.rollback()
            task = await repo.get_parsing_task(task_id)
            doc = await repo.get_by_id(document_id)
            if task:
                await repo.update_parsing_task(
                    task,
                    status="failed",
                    finished_at=datetime.now(timezone.utc),
                    progress=100,
                    message="解析失败",
                    error_message=str(exc),
                )
            if doc:
                await repo.update(doc, status="parse_failed")
            await db.commit()
            raise HTTPException(status_code=400, detail=f"解析失败: {exc}") from exc

        await db.refresh(task)
        logger.info(f"解析任务完成: task_id={task.id} doc_id={document_id}")
        return ParsingTaskRead.model_validate(task)

    async def _run_parse_pipeline(
        self,
        db: AsyncSession,
        repo: DocumentRepository,
        task_id: uuid.UUID,
        document_id: uuid.UUID,
    ) -> None:
        task = await repo.get_parsing_task(task_id)
        if not task:
            return

        doc = await repo.get_by_id(document_id)
        if not doc or not doc.file_id:
            raise ValueError("文献或文件记录不存在")

        file_repo = FileRepository(db)
        file_obj = await file_repo.get_by_id(doc.file_id)
        if not file_obj:
            raise ValueError("文件记录不存在")

        content = await minio_service.get_object_bytes(file_obj.object_name)
        await repo.update_parsing_task(task, progress=25, message="正在提取正文")

        pages = text_extraction_service.extract_pages(file_obj.original_filename, content)
        text_length = sum(len(page["text"]) for page in pages)
        await repo.update_parsing_task(task, progress=45, message="正在切分文本")

        chunks = chunking_service.split_pages(pages)
        knowledge_repo = KnowledgeRepository(db)
        await knowledge_repo.clear_document_results(document_id)
        chunk_rows = await knowledge_repo.create_chunks(document_id, chunks)
        chunk_id_map = {row.chunk_index: row.id for row in chunk_rows}
        await repo.update_parsing_task(task, progress=65, message="正在抽取知识实体")

        mentions, relations = knowledge_extraction_service.extract_from_chunks(chunks)
        extraction_candidates = await hybrid_extraction_service.extract_candidates(
            chunks=chunks,
            rule_mentions=mentions,
            rule_relations=relations,
        )
        await knowledge_repo.create_extraction_candidates(
            document_id=document_id,
            candidates=extraction_candidates,
            chunk_id_map=chunk_id_map,
        )
        entity_map: dict[tuple[str, str], uuid.UUID] = {}
        for mention in mentions:
            entity = await knowledge_repo.get_or_create_entity(
                entity_type=mention["entity_type"],
                name=mention["name"],
                aliases=mention.get("aliases", []),
                description=mention.get("description"),
                metadata=mention.get("metadata", {}),
            )
            entity_map[(mention["entity_type"], mention["name"])] = entity.id
            await knowledge_repo.create_mention(
                document_id=document_id,
                chunk_id=chunk_id_map.get(mention["chunk_index"]),
                entity_id=entity.id,
                frequency=mention["frequency"],
                evidence_text=mention.get("evidence_text"),
                metadata={"chunk_index": mention["chunk_index"]},
            )

        await repo.update_parsing_task(task, progress=82, message="正在构建实体关系")
        for relation in relations:
            source_id = entity_map.get((relation["source_type"], relation["source_name"]))
            target_id = entity_map.get((relation["target_type"], relation["target_name"]))
            if not source_id or not target_id:
                continue
            await knowledge_repo.create_relation(
                source_entity_id=source_id,
                target_entity_id=target_id,
                relation_type=relation["relation_type"],
                weight=relation["weight"],
                document_id=document_id,
                chunk_id=chunk_id_map.get(relation["chunk_index"]),
                evidence_text=relation.get("evidence_text"),
                metadata={"chunk_index": relation["chunk_index"], **relation.get("metadata", {})},
            )

        await repo.update_parsing_task(
            task,
            status="success",
            finished_at=datetime.now(timezone.utc),
            progress=100,
            message="解析、切片、知识抽取完成",
            result={
                "pages": len(pages),
                "text_length": text_length,
                "chunks": len(chunks),
                "mentions": len(mentions),
                "relations": len(relations),
                "extraction_candidates": len(extraction_candidates),
            },
        )
        await repo.update(doc, status="parsed")

        await db.commit()


parsing_service = ParsingService()
