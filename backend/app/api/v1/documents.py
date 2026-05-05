import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Form, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.db.session import AsyncSessionLocal
from app.db.session import get_db
from app.schemas.common import ApiResponse, PageResult
from app.schemas.document import (
    DocumentDetail,
    DocumentListQuery,
    DocumentMetadataPreview,
    DocumentRead,
    DocumentUpdate,
    DocumentUploadForm,
    DocumentUploadResponse,
    MetadataQualityItem,
    MetadataQualitySummary,
)
from app.schemas.parsing_task import ParsingTaskRead
from app.services.document_service import document_service
from app.services.metadata_extraction_service import metadata_extraction_service
from app.services.metadata_quality_service import metadata_quality_service
from app.services.parsing_service import parsing_service

router = APIRouter()


@router.post("/upload", response_model=ApiResponse[DocumentUploadResponse])
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="上传的文献文件"),
    title: str | None = Form(default=None),
    document_type: str = Form(default="other"),
    language: str = Form(default="unknown"),
    authors: str | None = Form(default=None),
    institutions: str | None = Form(default=None),
    keywords: str | None = Form(default=None),
    publication_year: int | None = Form(default=None),
    source: str | None = Form(default=None),
    description: str | None = Form(default=None),
    db: AsyncSession = Depends(get_db),
):
    form = DocumentUploadForm(
        title=title,
        document_type=document_type,
        language=language,
        authors=authors,
        institutions=institutions,
        keywords=keywords,
        publication_year=publication_year,
        source=source,
        description=description,
    )
    result = await document_service.upload_document(db, file, form)
    if not result.duplicated:
        background_tasks.add_task(auto_parse_document, result.document.id)
    msg = result.message
    return ApiResponse.ok(result, message=msg)


async def auto_parse_document(document_id: uuid.UUID) -> None:
    async with AsyncSessionLocal() as session:
        try:
            await parsing_service.trigger_parse(session, document_id)
            logger.info(f"上传后自动解析完成: doc_id={document_id}")
        except Exception as exc:
            logger.error(f"上传后自动解析失败: doc_id={document_id} error={exc}")


@router.get("", response_model=ApiResponse[PageResult[DocumentRead]])
async def list_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    keyword: str | None = Query(default=None),
    document_type: str | None = Query(default=None),
    language: str | None = Query(default=None),
    status: str | None = Query(default=None),
    publication_year: int | None = Query(default=None),
    sort_by: str = Query(default="created_at"),
    sort_order: str = Query(default="desc"),
    db: AsyncSession = Depends(get_db),
):
    query = DocumentListQuery(
        page=page,
        page_size=page_size,
        keyword=keyword,
        document_type=document_type,
        language=language,
        status=status,
        publication_year=publication_year,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    result = await document_service.list_documents(db, query)
    return ApiResponse.ok(result)


@router.get("/stats", response_model=ApiResponse[dict])
async def get_stats(db: AsyncSession = Depends(get_db)):
    stats = await document_service.get_stats(db)
    return ApiResponse.ok(stats)


@router.get("/metadata-quality", response_model=ApiResponse[PageResult[MetadataQualityItem]])
async def list_metadata_quality(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    severity: str | None = Query(default=None),
    field: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    include_clean: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
):
    result = await metadata_quality_service.list_quality(
        db,
        page=page,
        page_size=page_size,
        severity=severity,
        field=field,
        keyword=keyword,
        include_clean=include_clean,
    )
    return ApiResponse.ok(result)


@router.get("/metadata-quality/summary", response_model=ApiResponse[MetadataQualitySummary])
async def get_metadata_quality_summary(db: AsyncSession = Depends(get_db)):
    summary = await metadata_quality_service.summary(db)
    return ApiResponse.ok(summary)


@router.post("/metadata-preview", response_model=ApiResponse[DocumentMetadataPreview])
async def preview_metadata(
    file: UploadFile = File(..., description="需要识别元数据的文献文件"),
):
    content = await file.read()
    result = metadata_extraction_service.preview(file.filename or "unknown", content)
    return ApiResponse.ok(DocumentMetadataPreview(**result))


@router.get("/{document_id}", response_model=ApiResponse[DocumentDetail])
async def get_document(document_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    doc = await document_service.get_document(db, document_id)
    return ApiResponse.ok(doc)


@router.put("/{document_id}", response_model=ApiResponse[DocumentRead])
async def update_document(
    document_id: uuid.UUID,
    update: DocumentUpdate,
    db: AsyncSession = Depends(get_db),
):
    doc = await document_service.update_document(db, document_id, update)
    return ApiResponse.ok(doc)


@router.delete("/{document_id}", response_model=ApiResponse[None])
async def delete_document(document_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    await document_service.delete_document(db, document_id)
    return ApiResponse.ok(None, message="文献已删除")


@router.get("/{document_id}/preview-url", response_model=ApiResponse[dict])
async def get_preview_url(document_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    url = await document_service.get_preview_url(db, document_id)
    return ApiResponse.ok({"url": url})


@router.get("/{document_id}/parsing-tasks", response_model=ApiResponse[list[ParsingTaskRead]])
async def get_parsing_tasks(document_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    tasks = await document_service.get_parsing_tasks(db, document_id)
    return ApiResponse.ok(tasks)
