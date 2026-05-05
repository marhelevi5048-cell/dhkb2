import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.common import ApiResponse
from app.schemas.parsing_task import ParsingTaskRead
from app.services.parsing_service import parsing_service

router = APIRouter()


@router.post("/documents/{document_id}/parse", response_model=ApiResponse[ParsingTaskRead])
async def trigger_parse(document_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    task = await parsing_service.trigger_parse(db, document_id)
    return ApiResponse.ok(task, message="解析任务已触发")
