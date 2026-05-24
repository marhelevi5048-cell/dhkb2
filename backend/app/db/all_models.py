# 导入所有模型以确保 Alembic 能发现它们
from app.models.document import Document  # noqa: F401
from app.models.document_chunk import DocumentChunk  # noqa: F401
from app.models.document_entity_mention import DocumentEntityMention  # noqa: F401
from app.models.extraction_candidate import ExtractionCandidate  # noqa: F401
from app.models.file_object import FileObject  # noqa: F401
from app.models.knowledge_entity import KnowledgeEntity  # noqa: F401
from app.models.knowledge_relation import KnowledgeRelation  # noqa: F401
from app.models.parsing_task import ParsingTask  # noqa: F401
