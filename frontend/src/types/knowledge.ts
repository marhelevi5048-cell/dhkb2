export type EntityType =
  | 'problem'
  | 'scenario'
  | 'theory'
  | 'method'
  | 'technology'
  | 'tool'
  | 'data_object'
  | 'outcome'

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

export interface DocumentKnowledge {
  chunks: DocumentChunk[]
  mentions: DocumentMention[]
  relations: KnowledgeRelation[]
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
}

export interface RecommendationResponse {
  parsed_entities: KnowledgeEntity[]
  plans: RecommendationPlan[]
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
  online_cases: OnlineCase[]
  graph_reasoning: GraphReasoningStep[]
  agent_steps: SolutionAgentStep[]
}
