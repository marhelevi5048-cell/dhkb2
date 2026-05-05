import uuid
from typing import BinaryIO

from fastapi import HTTPException, UploadFile
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.repositories.document_repository import DocumentRepository
from app.repositories.file_repository import FileRepository
from app.schemas.common import PageResult
from app.schemas.document import (
    DocumentDetail,
    DocumentListQuery,
    DocumentRead,
    DocumentUpdate,
    DocumentUploadForm,
    DocumentUploadResponse,
)
from app.schemas.parsing_task import ParsingTaskRead
from app.services.minio_service import minio_service
from app.utils.file_utils import (
    build_object_name,
    get_extension,
    is_allowed_extension,
    normalize_filename,
)
from app.utils.hash_utils import compute_sha256


class DocumentService:
    async def upload_document(
        self,
        db: AsyncSession,
        file: UploadFile,
        form: DocumentUploadForm,
    ) -> DocumentUploadResponse:
        filename = file.filename or "unknown"
        extension = get_extension(filename)

        if not is_allowed_extension(filename, settings.allowed_extensions_set):
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件类型: .{extension}，允许类型: {settings.ALLOWED_EXTENSIONS}",
            )

        content = await file.read()
        if len(content) > settings.max_upload_size_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"文件大小超出限制: 最大 {settings.MAX_UPLOAD_SIZE_MB}MB",
            )

        import io
        file_obj_io = io.BytesIO(content)
        content_hash = compute_sha256(file_obj_io)

        doc_repo = DocumentRepository(db)
        file_repo = FileRepository(db)

        existing_doc = await doc_repo.get_by_hash(content_hash)
        if existing_doc:
            logger.info(f"发现重复文件 hash={content_hash}, 返回已有文献 id={existing_doc.id}")
            return DocumentUploadResponse(
                document=DocumentRead.model_validate(existing_doc),
                duplicated=True,
                message="该文件已存在，返回已有文献记录。",
            )

        normalized_name = normalize_filename(filename)
        doc_id = uuid.uuid4()
        object_name = build_object_name(str(doc_id), normalized_name)
        content_type = file.content_type or "application/octet-stream"

        file_obj_io.seek(0)
        etag = await minio_service.upload_file(
            file_obj=file_obj_io,
            object_name=object_name,
            content_type=content_type,
            file_size=len(content),
        )

        file_record = await file_repo.create(
            bucket=settings.MINIO_BUCKET_DOCUMENTS,
            object_name=object_name,
            original_filename=filename,
            content_type=content_type,
            file_size=len(content),
            etag=etag,
            content_hash=content_hash,
            extension=extension,
            storage_status="uploaded",
        )

        title = form.title or filename
        doc = await doc_repo.create(
            id=doc_id,
            title=title,
            original_filename=filename,
            normalized_filename=normalized_name,
            document_type=form.document_type,
            language=form.language,
            authors=form.get_authors(),
            institutions=form.get_institutions(),
            keywords=form.get_keywords(),
            publication_year=form.publication_year,
            source=form.source,
            description=form.description,
            status="uploaded",
            file_id=file_record.id,
            content_hash=content_hash,
        )

        await doc_repo.create_parsing_task(document_id=doc.id, task_type="parse_text")
        await db.commit()

        logger.info(f"文献上传成功: id={doc.id} title={doc.title!r}")
        return DocumentUploadResponse(
            document=DocumentRead.model_validate(doc),
            duplicated=False,
            message="文献上传成功。",
        )

    async def list_documents(
        self, db: AsyncSession, query: DocumentListQuery
    ) -> PageResult[DocumentRead]:
        repo = DocumentRepository(db)
        items, total = await repo.list_documents(query)
        return PageResult(
            items=[DocumentRead.model_validate(d) for d in items],
            total=total,
            page=query.page,
            page_size=query.page_size,
        )

    async def get_document(self, db: AsyncSession, doc_id: uuid.UUID) -> DocumentDetail:
        repo = DocumentRepository(db)
        doc = await repo.get_detail(doc_id)
        if not doc:
            raise HTTPException(status_code=404, detail="文献不存在")
        return DocumentDetail.model_validate(doc)

    async def update_document(
        self, db: AsyncSession, doc_id: uuid.UUID, update: DocumentUpdate
    ) -> DocumentRead:
        repo = DocumentRepository(db)
        doc = await repo.get_by_id(doc_id)
        if not doc:
            raise HTTPException(status_code=404, detail="文献不存在")

        update_data = update.model_dump(exclude_none=True)
        doc = await repo.update(doc, **update_data)
        await db.commit()
        return DocumentRead.model_validate(doc)

    async def delete_document(self, db: AsyncSession, doc_id: uuid.UUID) -> None:
        repo = DocumentRepository(db)
        doc = await repo.get_by_id(doc_id)
        if not doc:
            raise HTTPException(status_code=404, detail="文献不存在")
        await repo.soft_delete(doc)
        await db.commit()
        logger.info(f"文献已软删除: id={doc_id}")

    async def get_preview_url(self, db: AsyncSession, doc_id: uuid.UUID) -> str:
        repo = DocumentRepository(db)
        doc = await repo.get_by_id(doc_id)
        if not doc:
            raise HTTPException(status_code=404, detail="文献不存在")

        file_repo = FileRepository(db)
        file_obj = await file_repo.get_by_id(doc.file_id) if doc.file_id else None
        if not file_obj:
            raise HTTPException(status_code=404, detail="文件记录不存在")

        url = await minio_service.get_presigned_url(file_obj.object_name)
        return url

    async def get_parsing_tasks(
        self, db: AsyncSession, doc_id: uuid.UUID
    ) -> list[ParsingTaskRead]:
        repo = DocumentRepository(db)
        doc = await repo.get_by_id(doc_id)
        if not doc:
            raise HTTPException(status_code=404, detail="文献不存在")
        tasks = await repo.get_parsing_tasks(doc_id)
        return [ParsingTaskRead.model_validate(t) for t in tasks]

    async def get_stats(self, db: AsyncSession) -> dict:
        from sqlalchemy import func, select
        from app.models.document import Document
        from app.models.file_object import FileObject

        total_res = await db.execute(
            select(func.count(Document.id)).where(Document.deleted_at.is_(None))
        )
        paper_res = await db.execute(
            select(func.count(Document.id)).where(
                Document.deleted_at.is_(None), Document.document_type == "paper"
            )
        )
        report_res = await db.execute(
            select(func.count(Document.id)).where(
                Document.deleted_at.is_(None), Document.document_type == "project_report"
            )
        )
        pending_res = await db.execute(
            select(func.count(Document.id)).where(
                Document.deleted_at.is_(None), Document.status == "uploaded"
            )
        )
        parsed_res = await db.execute(
            select(func.count(Document.id)).where(
                Document.deleted_at.is_(None), Document.status == "parsed"
            )
        )
        file_res = await db.execute(
            select(func.count(FileObject.id)).where(FileObject.storage_status == "uploaded")
        )

        return {
            "total": total_res.scalar_one(),
            "paper": paper_res.scalar_one(),
            "project_report": report_res.scalar_one(),
            "pending_parse": pending_res.scalar_one(),
            "parsed": parsed_res.scalar_one(),
            "file_count": file_res.scalar_one(),
        }


document_service = DocumentService()
