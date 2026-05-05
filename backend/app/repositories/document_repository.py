import uuid
from datetime import datetime, timezone

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.document import Document
from app.models.parsing_task import ParsingTask
from app.schemas.document import DocumentListQuery


class DocumentRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, **kwargs) -> Document:
        doc = Document(**kwargs)
        self.db.add(doc)
        await self.db.flush()
        await self.db.refresh(doc)
        return doc

    async def get_by_id(self, doc_id: uuid.UUID, include_deleted: bool = False) -> Document | None:
        q = select(Document).where(Document.id == doc_id)
        if not include_deleted:
            q = q.where(Document.deleted_at.is_(None))
        result = await self.db.execute(q)
        return result.scalar_one_or_none()

    async def get_detail(self, doc_id: uuid.UUID) -> Document | None:
        q = (
            select(Document)
            .options(
                selectinload(Document.file_object),
                selectinload(Document.parsing_tasks),
            )
            .where(Document.id == doc_id, Document.deleted_at.is_(None))
        )
        result = await self.db.execute(q)
        return result.scalar_one_or_none()

    async def get_by_hash(self, content_hash: str) -> Document | None:
        result = await self.db.execute(
            select(Document).where(
                Document.content_hash == content_hash,
                Document.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def list_documents(self, query: DocumentListQuery) -> tuple[list[Document], int]:
        base_q = select(Document).where(Document.deleted_at.is_(None))

        if query.keyword:
            base_q = base_q.where(Document.title.ilike(f"%{query.keyword}%"))
        if query.document_type:
            base_q = base_q.where(Document.document_type == query.document_type)
        if query.language:
            base_q = base_q.where(Document.language == query.language)
        if query.status:
            base_q = base_q.where(Document.status == query.status)
        if query.publication_year:
            base_q = base_q.where(Document.publication_year == query.publication_year)

        count_q = select(func.count()).select_from(base_q.subquery())
        total_result = await self.db.execute(count_q)
        total = total_result.scalar_one()

        sort_col = getattr(Document, query.sort_by, Document.created_at)
        if query.sort_order.lower() == "asc":
            base_q = base_q.order_by(sort_col.asc())
        else:
            base_q = base_q.order_by(sort_col.desc())

        offset = (query.page - 1) * query.page_size
        base_q = base_q.offset(offset).limit(query.page_size)

        result = await self.db.execute(base_q)
        items = list(result.scalars().all())
        return items, total

    async def update(self, doc: Document, **kwargs) -> Document:
        for key, value in kwargs.items():
            if value is not None:
                setattr(doc, key, value)
        doc.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        await self.db.refresh(doc)
        return doc

    async def soft_delete(self, doc: Document) -> None:
        doc.deleted_at = datetime.now(timezone.utc)
        await self.db.flush()

    async def get_parsing_tasks(self, doc_id: uuid.UUID) -> list[ParsingTask]:
        result = await self.db.execute(
            select(ParsingTask)
            .where(ParsingTask.document_id == doc_id)
            .order_by(ParsingTask.created_at.desc())
        )
        return list(result.scalars().all())

    async def create_parsing_task(self, document_id: uuid.UUID, task_type: str = "parse_text") -> ParsingTask:
        task = ParsingTask(document_id=document_id, task_type=task_type, status="pending")
        self.db.add(task)
        await self.db.flush()
        await self.db.refresh(task)
        return task

    async def get_parsing_task(self, task_id: uuid.UUID) -> ParsingTask | None:
        result = await self.db.execute(
            select(ParsingTask).where(ParsingTask.id == task_id)
        )
        return result.scalar_one_or_none()

    async def update_parsing_task(self, task: ParsingTask, **kwargs) -> ParsingTask:
        for key, value in kwargs.items():
            setattr(task, key, value)
        task.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        await self.db.refresh(task)
        return task
