import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.file_repository import FileRepository
from app.schemas.common import ApiResponse
from app.schemas.file_object import FileObjectRead

router = APIRouter()


@router.get("/{file_id}", response_model=ApiResponse[FileObjectRead])
async def get_file_object(file_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    repo = FileRepository(db)
    obj = await repo.get_by_id(file_id)
    if not obj:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="文件记录不存在")
    return ApiResponse.ok(FileObjectRead.model_validate(obj))
