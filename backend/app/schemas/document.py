import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, field_validator

from app.schemas.file_object import FileObjectRead
from app.schemas.parsing_task import ParsingTaskRead


class DocumentCreate(BaseModel):
    title: str = Field(..., max_length=512)
    document_type: str = Field(default="other", max_length=64)
    language: str = Field(default="unknown", max_length=32)
    authors: list[str] = Field(default_factory=list)
    institutions: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    publication_year: int | None = None
    source: str | None = Field(default=None, max_length=512)
    abstract: str | None = None
    description: str | None = None


class DocumentUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=512)
    document_type: str | None = Field(default=None, max_length=64)
    language: str | None = Field(default=None, max_length=32)
    authors: list[str] | None = None
    institutions: list[str] | None = None
    keywords: list[str] | None = None
    publication_year: int | None = None
    source: str | None = Field(default=None, max_length=512)
    abstract: str | None = None
    description: str | None = None
    status: str | None = Field(default=None, max_length=32)


class DocumentRead(BaseModel):
    id: uuid.UUID
    title: str
    original_filename: str
    normalized_filename: str | None
    document_type: str
    language: str
    authors: list[Any]
    institutions: list[Any]
    keywords: list[Any]
    publication_year: int | None
    source: str | None
    abstract: str | None
    description: str | None
    status: str
    file_id: uuid.UUID | None
    content_hash: str | None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None

    model_config = {"from_attributes": True}


class DocumentDetail(DocumentRead):
    file_object: FileObjectRead | None = None
    parsing_tasks: list[ParsingTaskRead] = Field(default_factory=list)


class DocumentListQuery(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    keyword: str | None = None
    document_type: str | None = None
    language: str | None = None
    status: str | None = None
    publication_year: int | None = None
    sort_by: str = Field(default="created_at")
    sort_order: str = Field(default="desc")


class DocumentUploadForm(BaseModel):
    title: str | None = Field(default=None, max_length=512)
    document_type: str = Field(default="other", max_length=64)
    language: str = Field(default="unknown", max_length=32)
    authors: str | None = None
    institutions: str | None = None
    keywords: str | None = None
    publication_year: int | None = None
    source: str | None = Field(default=None, max_length=512)
    description: str | None = None

    def parse_list_field(self, value: str | None) -> list[str]:
        if not value:
            return []
        value = value.strip()
        if value.startswith("["):
            import json
            try:
                return json.loads(value)
            except Exception:
                pass
        return [v.strip() for v in value.split(",") if v.strip()]

    def get_authors(self) -> list[str]:
        return self.parse_list_field(self.authors)

    def get_institutions(self) -> list[str]:
        return self.parse_list_field(self.institutions)

    def get_keywords(self) -> list[str]:
        return self.parse_list_field(self.keywords)


class DocumentMetadataPreview(BaseModel):
    title: str | None = None
    document_type: str = "other"
    language: str = "unknown"
    authors: list[str] = Field(default_factory=list)
    institutions: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    publication_year: int | None = None
    source: str | None = None
    description: str | None = None
    confidence: str = "low"
    warnings: list[str] = Field(default_factory=list)


class DocumentUploadResponse(BaseModel):
    document: DocumentRead
    duplicated: bool = False
    message: str = ""


class MetadataQualityIssue(BaseModel):
    field: str
    severity: str
    message: str
    current_value: Any = None
    suggested_value: Any = None
    can_auto_fix: bool = False


class MetadataQualityItem(BaseModel):
    document: DocumentRead
    issue_count: int
    max_severity: str
    score: int
    issues: list[MetadataQualityIssue] = Field(default_factory=list)


class MetadataQualitySummary(BaseModel):
    total_documents: int
    issue_documents: int
    clean_documents: int
    high: int
    medium: int
    low: int
    by_field: dict[str, int] = Field(default_factory=dict)
