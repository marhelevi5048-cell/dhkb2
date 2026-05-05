import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.file_object import FileObject


class FileRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, **kwargs) -> FileObject:
        obj = FileObject(**kwargs)
        self.db.add(obj)
        await self.db.flush()
        await self.db.refresh(obj)
        return obj

    async def get_by_id(self, file_id: uuid.UUID) -> FileObject | None:
        result = await self.db.execute(
            select(FileObject).where(FileObject.id == file_id)
        )
        return result.scalar_one_or_none()

    async def get_by_hash(self, content_hash: str) -> FileObject | None:
        result = await self.db.execute(
            select(FileObject).where(FileObject.content_hash == content_hash)
        )
        return result.scalar_one_or_none()

    async def mark_deleted(self, file_id: uuid.UUID) -> None:
        obj = await self.get_by_id(file_id)
        if obj:
            obj.storage_status = "deleted"
            await self.db.flush()
