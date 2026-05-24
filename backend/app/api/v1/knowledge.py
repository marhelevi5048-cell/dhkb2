import asyncio
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.knowledge_repository import KnowledgeRepository
from app.schemas.common import ApiResponse
from app.schemas.knowledge import (
    DocumentChunkRead,
    DocumentKnowledgeRead,
    DocumentMentionRead,
    ExtractionCandidateBatchReviewRequest,
    ExtractionCandidateReviewRequest,
    ExtractionCandidateRead,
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
from app.services.llm_client_service import llm_client_service
from app.services.llm_solution_service import llm_solution_service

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
            candidates=[_candidate_read(row) for row in data["candidates"]],
        )
    )


@router.get("/extraction-candidates", response_model=ApiResponse[list[ExtractionCandidateRead]])
async def list_extraction_candidates(
    document_id: uuid.UUID | None = Query(default=None),
    status: str | None = Query(default=None),
    candidate_type: str | None = Query(default=None),
    entity_type: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    min_confidence: int | None = Query(default=None, ge=0, le=100),
    limit: int = Query(default=200, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    repo = KnowledgeRepository(db)
    rows = await repo.list_extraction_candidates(
        document_id=document_id,
        status=status,
        candidate_type=candidate_type,
        entity_type=entity_type,
        keyword=keyword,
        min_confidence=min_confidence,
        limit=limit,
    )
    return ApiResponse.ok([_candidate_read(row) for row in rows])


@router.post("/extraction-candidates/{candidate_id}/review", response_model=ApiResponse[ExtractionCandidateRead])
async def review_extraction_candidate(
    candidate_id: uuid.UUID,
    request: ExtractionCandidateReviewRequest,
    db: AsyncSession = Depends(get_db),
):
    repo = KnowledgeRepository(db)
    try:
        row = await repo.review_extraction_candidate(candidate_id, request.status)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not row:
        raise HTTPException(status_code=404, detail="候选项不存在")
    await db.commit()
    return ApiResponse.ok(_candidate_read(row), message="候选项审核状态已更新")


@router.post("/extraction-candidates/batch-review", response_model=ApiResponse[list[ExtractionCandidateRead]])
async def batch_review_extraction_candidates(
    request: ExtractionCandidateBatchReviewRequest,
    db: AsyncSession = Depends(get_db),
):
    repo = KnowledgeRepository(db)
    try:
        rows = await repo.review_extraction_candidates(request.ids, request.status)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    await db.commit()
    return ApiResponse.ok(
        [_candidate_read(row) for row in rows],
        message=f"已更新 {len(rows)} 个候选项",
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


@router.post("/solution-report/stream")
async def generate_solution_report_stream(
    request: SolutionReportRequest,
    db: AsyncSession = Depends(get_db),
):
    async def event_stream():
        try:
            yield _stream_event(
                {
                    "type": "status",
                    "step": "需求解析",
                    "detail": "正在理解研究任务和限制条件...",
                }
            )
            await asyncio.sleep(0)
            yield _stream_event(
                {
                    "type": "status",
                    "step": "证据检索",
                    "detail": "正在检索知识图谱、文献原文和 bge-m3 向量证据...",
                }
            )

            context = await solution_agent_service.build_context(db, request)
            llm_configured = bool(llm_client_service.current_config())
            initial_report = solution_agent_service.response_from_context(
                context,
                markdown="",
                llm_pending=llm_configured,
            )
            yield _stream_event(
                {
                    "type": "meta",
                    "report": _report_stream_skeleton(initial_report.model_dump(mode="json")),
                }
            )
            yield _stream_event(
                {
                    "type": "status",
                    "step": "方案生成",
                    "detail": (
                        "正在调用外接模型，综合图谱路径和 RAG 文献证据生成完整方案..."
                        if llm_configured
                        else "未配置外接模型，正在使用本地模板生成完整方案..."
                    ),
                }
            )

            markdown = ""
            llm_used = False
            llm_error = ""
            if llm_configured:
                try:
                    async for chunk in llm_solution_service.stream_markdown(
                        title=context.title,
                        request=request,
                        parsed_entities=context.parsed_entities,
                        plans=context.plans,
                        evidence_documents=context.evidence_documents,
                        evidence_cards=context.evidence_cards,
                        online_cases=context.online_cases,
                        graph_reasoning=context.graph_reasoning,
                        structured_route=context.structured_route,
                    ):
                        markdown += chunk
                        yield _stream_event({"type": "chunk", "text": chunk})
                        await asyncio.sleep(0)
                    llm_used = bool(markdown.strip())
                except Exception as exc:
                    llm_error = str(exc)
                    yield _stream_event(
                        {
                            "type": "status",
                            "step": "本地回退",
                            "detail": f"外接模型调用失败，正在使用本地模板生成：{llm_error}",
                        }
                    )

            if not markdown.strip():
                markdown = context.local_markdown
                for chunk in _markdown_chunks(markdown):
                    yield _stream_event({"type": "chunk", "text": chunk})
                    await asyncio.sleep(0.02)
            else:
                markdown = llm_solution_service.clean_markdown(markdown)

            result = solution_agent_service.response_from_context(
                context,
                markdown=markdown,
                llm_used=llm_used,
                llm_error=llm_error,
            )
            payload = result.model_dump(mode="json")

            yield _stream_event({"type": "done", "report": payload})
        except Exception as exc:
            yield _stream_event({"type": "error", "message": str(exc)})

    return StreamingResponse(
        event_stream(),
        media_type="application/x-ndjson; charset=utf-8",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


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


def _candidate_read(row) -> ExtractionCandidateRead:
    return ExtractionCandidateRead(
        id=row.id,
        document_id=row.document_id,
        chunk_id=row.chunk_id,
        candidate_type=row.candidate_type,
        status=row.status,
        source=row.source,
        confidence=row.confidence,
        entity_type=row.entity_type,
        name=row.name,
        relation_type=row.relation_type,
        source_name=row.source_name,
        source_type=row.source_type,
        target_name=row.target_name,
        target_type=row.target_type,
        evidence_text=row.evidence_text,
        reason=row.reason,
        metadata=row.metadata_,
        created_at=row.created_at,
    )


def _stream_event(payload: dict) -> str:
    return f"{json.dumps(payload, ensure_ascii=False)}\n"


def _markdown_chunks(markdown: str, chunk_size: int = 220):
    for block in markdown.splitlines(keepends=True):
        if not block:
            continue
        if len(block) <= chunk_size:
            yield block
            continue
        for start in range(0, len(block), chunk_size):
            yield block[start : start + chunk_size]


def _report_stream_skeleton(payload: dict) -> dict:
    return {
        "title": payload.get("title", "数字人文技术与工具选型方案"),
        "summary": payload.get("summary", ""),
        "markdown": "",
        "parsed_entities": payload.get("parsed_entities", []),
        "plans": [],
        "evidence_documents": [],
        "evidence_cards": payload.get("evidence_cards", []),
        "online_cases": [],
        "graph_reasoning": payload.get("graph_reasoning", []),
        "agent_steps": payload.get("agent_steps", []),
        "structured_route": payload.get("structured_route"),
        "quality_checks": payload.get("quality_checks", []),
    }
