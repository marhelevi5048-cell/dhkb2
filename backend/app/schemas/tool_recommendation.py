from __future__ import annotations

import uuid

from pydantic import BaseModel, Field


class ToolRecommendationRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=10)
    constraints: dict[str, str] = Field(default_factory=dict)


class ResearchTaskProfile(BaseModel):
    research_object: list[str] = Field(default_factory=list)
    data_objects: list[str] = Field(default_factory=list)
    scenario: list[str] = Field(default_factory=list)
    methods: list[str] = Field(default_factory=list)
    outputs: list[str] = Field(default_factory=list)
    constraints: dict[str, str] = Field(default_factory=dict)


class ToolScoreBreakdown(BaseModel):
    scenario_score: int = Field(ge=0, le=100)
    method_score: int = Field(ge=0, le=100)
    data_score: int = Field(ge=0, le=100)
    usability_score: int = Field(ge=0, le=100)
    evidence_score: int = Field(ge=0, le=100)
    constraint_score: int = Field(ge=0, le=100)


class ToolRecommendationEvidence(BaseModel):
    document_id: uuid.UUID | None = None
    chunk_id: uuid.UUID | None = None
    title: str | None = None
    text: str
    source: str | None = None


class ToolRecommendationItem(BaseModel):
    name: str
    rank: int
    score: float
    score_breakdown: ToolScoreBreakdown
    reason: str
    suitable_for: list[str] = Field(default_factory=list)
    methods: list[str] = Field(default_factory=list)
    data_objects: list[str] = Field(default_factory=list)
    outputs: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    evidence: list[ToolRecommendationEvidence] = Field(default_factory=list)
    evidence_note: str | None = None


class EvaluationDimension(BaseModel):
    name: str
    weight: float
    description: str


class EvaluationComparisonItem(BaseModel):
    dimension: str
    this_system: str
    general_llm: str


class EvaluationFramework(BaseModel):
    summary: str
    dimensions: list[EvaluationDimension]
    comparison_with_general_llm: list[EvaluationComparisonItem]


class ToolRecommendationResponse(BaseModel):
    task_profile: ResearchTaskProfile
    top_recommendation: ToolRecommendationItem | None = None
    alternatives: list[ToolRecommendationItem] = Field(default_factory=list)
    all_ranked_tools: list[ToolRecommendationItem] = Field(default_factory=list)
    evaluation_framework: EvaluationFramework
