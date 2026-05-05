import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.knowledge_repository import KnowledgeRepository
from app.schemas.common import ApiResponse
from app.schemas.knowledge import (
    DocumentChunkRead,
    DocumentKnowledgeRead,
    DocumentMentionRead,
    KnowledgeEntityRead,
    KnowledgeRelationRead,
    OnlineCaseRead,
    RecommendationRequest,
    RecommendationResponse,
    SolutionReportRequest,
    SolutionReportResponse,
)
from app.services.recommendation_service import recommendation_service
from app.services.online_case_service import online_case_service
from app.services.solution_agent_service import solution_agent_service

router = APIRouter()


@router.get("/entities", response_model=ApiResponse[list[KnowledgeEntityRead]])
async def list_entities(
    entity_type: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    repo = KnowledgeRepository(db)
    rows = await repo.list_entities(entity_type=entity_type, keyword=keyword)
    return ApiResponse.ok([KnowledgeEntityRead(**row) for row in rows])


@router.get("/relations", response_model=ApiResponse[list[KnowledgeRelationRead]])
async def list_relations(
    relation_type: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    repo = KnowledgeRepository(db)
    relations = await repo.list_relations(relation_type=relation_type)
    return ApiResponse.ok([_relation_read(row) for row in relations])


@router.get("/online-cases", response_model=ApiResponse[list[OnlineCaseRead]])
async def list_online_cases():
    return ApiResponse.ok(online_case_service.list_cases())


@router.get("/documents/{document_id}", response_model=ApiResponse[DocumentKnowledgeRead])
async def get_document_knowledge(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    repo = KnowledgeRepository(db)
    data = await repo.get_document_knowledge(document_id)
    return ApiResponse.ok(
        DocumentKnowledgeRead(
            chunks=[
                DocumentChunkRead(
                    id=row.id,
                    document_id=row.document_id,
                    chunk_index=row.chunk_index,
                    page_number=row.page_number,
                    section_title=row.section_title,
                    content=row.content,
                    token_count=row.token_count,
                    metadata=row.metadata_,
                )
                for row in data["chunks"]
            ],
            mentions=[
                DocumentMentionRead(
                    id=row.id,
                    document_id=row.document_id,
                    chunk_id=row.chunk_id,
                    entity_id=row.entity_id,
                    entity_type=row.entity.entity_type,
                    entity_name=row.entity.name,
                    frequency=row.frequency,
                    evidence_text=row.evidence_text,
                )
                for row in data["mentions"]
            ],
            relations=[_relation_read(row) for row in data["relations"]],
        )
    )


@router.post("/recommendations", response_model=ApiResponse[RecommendationResponse])
async def recommend(
    request: RecommendationRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await recommendation_service.recommend(db, request)
    return ApiResponse.ok(result)


@router.post("/solution-report", response_model=ApiResponse[SolutionReportResponse])
async def generate_solution_report(
    request: SolutionReportRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await solution_agent_service.generate(db, request)
    return ApiResponse.ok(result)


def _relation_read(row) -> KnowledgeRelationRead:
    return KnowledgeRelationRead(
        id=row.id,
        source_entity_id=row.source_entity_id,
        source_name=row.source_entity.name,
        source_type=row.source_entity.entity_type,
        target_entity_id=row.target_entity_id,
        target_name=row.target_entity.name,
        target_type=row.target_entity.entity_type,
        relation_type=row.relation_type,
        weight=row.weight,
        document_id=row.document_id,
        chunk_id=row.chunk_id,
        evidence_text=row.evidence_text,
    )
