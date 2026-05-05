import uuid
from datetime import datetime
from pydantic import BaseModel


class FileObjectRead(BaseModel):
    id: uuid.UUID
    bucket: str
    object_name: str
    original_filename: str
    content_type: str | None
    file_size: int | None
    etag: str | None
    content_hash: str | None
    extension: str | None
    storage_status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
