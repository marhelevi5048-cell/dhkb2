import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class KnowledgeEntityRead(BaseModel):
    id: uuid.UUID
    entity_type: str
    name: str
    description: str | None = None
    aliases: list = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)
    frequency: int = 0


class KnowledgeRelationRead(BaseModel):
    id: uuid.UUID
    source_entity_id: uuid.UUID
    source_name: str
    source_type: str
    target_entity_id: uuid.UUID
    target_name: str
    target_type: str
    relation_type: str
    weight: int
    document_id: uuid.UUID | None
    chunk_id: uuid.UUID | None
    evidence_text: str | None


class DocumentChunkRead(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID
    chunk_index: int
    page_number: int | None
    section_title: str | None
    content: str | None
    token_count: int | None
    metadata: dict = Field(default_factory=dict)


class DocumentMentionRead(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID
    chunk_id: uuid.UUID | None
    entity_id: uuid.UUID
    entity_type: str
    entity_name: str
    frequency: int
    evidence_text: str | None


class ExtractionCandidateRead(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID
    chunk_id: uuid.UUID | None = None
    candidate_type: str
    status: str
    source: str
    confidence: int
    entity_type: str | None = None
    name: str | None = None
    relation_type: str | None = None
    source_name: str | None = None
    source_type: str | None = None
    target_name: str | None = None
    target_type: str | None = None
    evidence_text: str | None = None
    reason: str | None = None
    metadata: dict = Field(default_factory=dict)
    created_at: datetime | None = None


class ExtractionCandidateReviewRequest(BaseModel):
    status: str = Field(..., pattern="^(accepted|rejected|pending)$")


class ExtractionCandidateBatchReviewRequest(BaseModel):
    ids: list[uuid.UUID] = Field(default_factory=list, min_length=1, max_length=200)
    status: str = Field(..., pattern="^(accepted|rejected|pending)$")


class DocumentKnowledgeRead(BaseModel):
    chunks: list[DocumentChunkRead]
    mentions: list[DocumentMentionRead]
    relations: list[KnowledgeRelationRead]
    candidates: list[ExtractionCandidateRead] = Field(default_factory=list)


class RecommendationRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    constraints: str | None = Field(default=None, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)


class RecommendationEvidence(BaseModel):
    document_id: uuid.UUID
    title: str
    authors: list[str] = Field(default_factory=list)
    publication_year: int | None = None
    source: str | None = None
    evidence_texts: list[str] = Field(default_factory=list)
    relation: str | None = None


class EvidenceCard(BaseModel):
    role: str
    role_label: str
    summary: str
    source_type: str
    source_title: str
    source_label: str
    document_id: uuid.UUID | None = None
    url: str | None = None
    reference_index: int | None = None
    evidence_text: str | None = None
    confidence: int = Field(default=70, ge=0, le=100)


class RecommendationTraceStep(BaseModel):
    stage: str
    detail: str
    items: list[str] = Field(default_factory=list)


class OnlineCaseRead(BaseModel):
    id: str
    title: str
    url: str
    organization: str | None = None
    description: str
    scenarios: list[str] = Field(default_factory=list)
    methods: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    data_objects: list[str] = Field(default_factory=list)
    takeaways: list[str] = Field(default_factory=list)
    score: int = 0


class RecommendationPlan(BaseModel):
    method: KnowledgeEntityRead
    technologies: list[KnowledgeEntityRead] = Field(default_factory=list)
    tools: list[KnowledgeEntityRead] = Field(default_factory=list)
    score: int
    completeness: float = 0
    centrality: float = 0
    toolchain: list[str] = Field(default_factory=list)
    path: list[str] = Field(default_factory=list)
    constraint_matches: list[str] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    evidence_documents: list[RecommendationEvidence] = Field(default_factory=list)
    evidence_chain: list[RecommendationTraceStep] = Field(default_factory=list)


class RecommendationResponse(BaseModel):
    parsed_entities: list[KnowledgeEntityRead]
    plans: list[RecommendationPlan]


class SolutionAgentStep(BaseModel):
    name: str
    status: str = "done"
    detail: str


class GraphReasoningStep(BaseModel):
    title: str
    detail: str
    items: list[str] = Field(default_factory=list)


class RouteEvidenceLink(BaseModel):
    label: str
    source_type: str
    title: str
    url: str | None = None
    reference_index: int | None = None
    evidence_text: str | None = None


class RouteOptionPlan(BaseModel):
    title: str
    summary: str
    toolchain: str
    suitable_for: str
    tradeoffs: list[str] = Field(default_factory=list)


class StructuredTechnologyRoute(BaseModel):
    project_goal: str
    data_materials: list[str] = Field(default_factory=list)
    core_tasks: list[str] = Field(default_factory=list)
    recommended_methods: list[str] = Field(default_factory=list)
    recommended_tools: list[str] = Field(default_factory=list)
    tool_combinations: list[str] = Field(default_factory=list)
    option_plans: list[RouteOptionPlan] = Field(default_factory=list)
    workflow_steps: list[str] = Field(default_factory=list)
    expected_outputs: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    alternatives: list[str] = Field(default_factory=list)
    evidence_links: list[RouteEvidenceLink] = Field(default_factory=list)


class QualityCheckItem(BaseModel):
    name: str
    status: str
    detail: str


class SolutionReportRequest(RecommendationRequest):
    audience: str | None = Field(default="数字人文课程或项目实践", max_length=200)
    max_plans: int = Field(default=3, ge=1, le=10)


class SolutionReportResponse(BaseModel):
    title: str
    summary: str
    markdown: str
    parsed_entities: list[KnowledgeEntityRead]
    plans: list[RecommendationPlan]
    evidence_documents: list[RecommendationEvidence] = Field(default_factory=list)
    evidence_cards: list[EvidenceCard] = Field(default_factory=list)
    online_cases: list[OnlineCaseRead] = Field(default_factory=list)
    graph_reasoning: list[GraphReasoningStep] = Field(default_factory=list)
    agent_steps: list[SolutionAgentStep] = Field(default_factory=list)
    structured_route: StructuredTechnologyRoute | None = None
    quality_checks: list[QualityCheckItem] = Field(default_factory=list)
