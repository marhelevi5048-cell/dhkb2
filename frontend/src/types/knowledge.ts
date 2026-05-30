export type EntityType =
  | 'problem'
  | 'scenario'
  | 'task'
  | 'theory'
  | 'method_family'
  | 'method'
  | 'technology'
  | 'tool'
  | 'data_object'
  | 'data_source'
  | 'process_step'
  | 'outcome'
  | 'constraint'
  | 'case'
  | 'place'
  | 'person'
  | 'organization'
  | 'work'
  | 'project'
  | 'event'

export interface KnowledgeEntity {
  id: string
  entity_type: EntityType | string
  name: string
  description: string | null
  aliases: string[]
  metadata: Record<string, unknown>
  frequency: number
}

export interface KnowledgeRelation {
  id: string
  source_entity_id: string
  source_name: string
  source_type: string
  target_entity_id: string
  target_name: string
  target_type: string
  relation_type: string
  weight: number
  document_id: string | null
  chunk_id: string | null
  evidence_text: string | null
}

export interface DocumentChunk {
  id: string
  document_id: string
  chunk_index: number
  page_number: number | null
  section_title: string | null
  content: string | null
  token_count: number | null
  metadata: Record<string, unknown>
}

export interface DocumentMention {
  id: string
  document_id: string
  chunk_id: string | null
  entity_id: string
  entity_type: string
  entity_name: string
  frequency: number
  evidence_text: string | null
}

export interface ExtractionCandidate {
  id: string
  document_id: string
  chunk_id: string | null
  candidate_type: 'entity' | 'relation' | string
  status: string
  source: string
  confidence: number
  entity_type: string | null
  name: string | null
  relation_type: string | null
  source_name: string | null
  source_type: string | null
  target_name: string | null
  target_type: string | null
  evidence_text: string | null
  reason: string | null
  metadata: Record<string, unknown>
  created_at: string | null
}

export interface DocumentKnowledge {
  chunks: DocumentChunk[]
  mentions: DocumentMention[]
  relations: KnowledgeRelation[]
  candidates: ExtractionCandidate[]
}

export interface RecommendationRequest {
  question: string
  constraints?: string
  top_k?: number
}

export interface RecommendationEvidence {
  document_id: string
  title: string
  authors: string[]
  publication_year: number | null
  source: string | null
  evidence_texts: string[]
  relation?: string | null
}

export interface EvidenceCard {
  role: string
  role_label: string
  summary: string
  source_type: string
  source_title: string
  source_label: string
  document_id: string | null
  url: string | null
  reference_index: number | null
  evidence_text: string | null
  confidence: number
}

export interface RecommendationTraceStep {
  stage: string
  detail: string
  items: string[]
}

export interface OnlineCase {
  id: string
  title: string
  url: string
  organization: string | null
  description: string
  scenarios: string[]
  methods: string[]
  technologies: string[]
  tools: string[]
  data_objects: string[]
  takeaways: string[]
  score: number
}

export interface RecommendationPlan {
  method: KnowledgeEntity
  technologies: KnowledgeEntity[]
  tools: KnowledgeEntity[]
  score: number
  completeness: number
  centrality: number
  toolchain: string[]
  path: string[]
  constraint_matches: string[]
  reasons: string[]
  evidence_documents: RecommendationEvidence[]
  evidence_chain: RecommendationTraceStep[]
}

export interface RecommendationResponse {
  parsed_entities: KnowledgeEntity[]
  plans: RecommendationPlan[]
}

export interface ToolRecommendationRequest {
  query: string
  top_k?: number
  constraints?: Record<string, string>
}

export interface ResearchTaskProfile {
  research_object: string[]
  data_objects: string[]
  scenario: string[]
  methods: string[]
  outputs: string[]
  constraints: Record<string, string>
}

export interface ToolScoreBreakdown {
  scenario_score: number
  method_score: number
  data_score: number
  usability_score: number
  evidence_score: number
  constraint_score: number
}

export interface ToolRecommendationEvidence {
  document_id: string | null
  chunk_id: string | null
  title: string | null
  text: string
  source: string | null
}

export interface ToolRecommendationItem {
  name: string
  rank: number
  score: number
  score_breakdown: ToolScoreBreakdown
  reason: string
  suitable_for: string[]
  methods: string[]
  data_objects: string[]
  outputs: string[]
  limitations: string[]
  evidence: ToolRecommendationEvidence[]
  evidence_note: string | null
}

export interface EvaluationDimension {
  name: string
  weight: number
  description: string
}

export interface EvaluationComparisonItem {
  dimension: string
  this_system: string
  general_llm: string
}

export interface EvaluationFramework {
  summary: string
  dimensions: EvaluationDimension[]
  comparison_with_general_llm: EvaluationComparisonItem[]
}

export interface ToolRecommendationResponse {
  task_profile: ResearchTaskProfile
  top_recommendation: ToolRecommendationItem | null
  alternatives: ToolRecommendationItem[]
  all_ranked_tools: ToolRecommendationItem[]
  evaluation_framework: EvaluationFramework
}

export interface SolutionAgentStep {
  name: string
  status: string
  detail: string
}

export interface GraphReasoningStep {
  title: string
  detail: string
  items: string[]
}

export interface RouteEvidenceLink {
  label: string
  source_type: string
  title: string
  url: string | null
  reference_index: number | null
  evidence_text: string | null
}

export interface RouteOptionPlan {
  title: string
  summary: string
  toolchain: string
  suitable_for: string
  tradeoffs: string[]
}

export interface StructuredTechnologyRoute {
  project_goal: string
  data_materials: string[]
  core_tasks: string[]
  recommended_methods: string[]
  recommended_tools: string[]
  tool_combinations: string[]
  option_plans: RouteOptionPlan[]
  workflow_steps: string[]
  expected_outputs: string[]
  risks: string[]
  alternatives: string[]
  evidence_links: RouteEvidenceLink[]
}

export interface QualityCheckItem {
  name: string
  status: 'pass' | 'warn' | 'fail' | 'running' | string
  detail: string
}

export interface SolutionReportRequest extends RecommendationRequest {
  audience?: string
  max_plans?: number
}

export interface SolutionReportResponse {
  title: string
  summary: string
  markdown: string
  parsed_entities: KnowledgeEntity[]
  plans: RecommendationPlan[]
  evidence_documents: RecommendationEvidence[]
  evidence_cards: EvidenceCard[]
  online_cases: OnlineCase[]
  graph_reasoning: GraphReasoningStep[]
  agent_steps: SolutionAgentStep[]
  structured_route: StructuredTechnologyRoute | null
  quality_checks: QualityCheckItem[]
}
