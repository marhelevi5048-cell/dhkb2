import uuid
from datetime import datetime
from pydantic import BaseModel


class ParsingTaskRead(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID
    task_type: str
    status: str
    progress: int
    message: str | None
    result: dict | None
    error_message: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
