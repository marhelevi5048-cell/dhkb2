import { get, post } from './request'
import type {
  DocumentKnowledge,
  ExtractionCandidate,
  KnowledgeEntity,
  KnowledgeRelation,
  OnlineCase,
  RecommendationRequest,
  RecommendationResponse,
  SolutionReportRequest,
  SolutionReportResponse,
  ToolRecommendationRequest,
  ToolRecommendationResponse,
} from '@/types/knowledge'

const BASE = '/api/v1/knowledge'
const RECOMMENDATION_BASE = '/api/v1/recommendations'
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export type SolutionReportStreamEvent =
  | { type: 'status'; step: string; detail: string }
  | { type: 'meta'; report: SolutionReportResponse }
  | { type: 'chunk'; text: string }
  | { type: 'done'; report: SolutionReportResponse }
  | { type: 'error'; message: string }

export interface SolutionReportStreamHandlers {
  onStatus?: (event: Extract<SolutionReportStreamEvent, { type: 'status' }>) => void
  onMeta?: (event: Extract<SolutionReportStreamEvent, { type: 'meta' }>) => void
  onChunk?: (event: Extract<SolutionReportStreamEvent, { type: 'chunk' }>) => void
  onDone?: (event: Extract<SolutionReportStreamEvent, { type: 'done' }>) => void
}

export const knowledgeApi = {
  entities(params: { entity_type?: string; keyword?: string } = {}) {
    return get<KnowledgeEntity[]>(`${BASE}/entities`, params)
  },

  relations(params: { relation_type?: string } = {}) {
    return get<KnowledgeRelation[]>(`${BASE}/relations`, params)
  },

  onlineCases() {
    return get<OnlineCase[]>(`${BASE}/online-cases`)
  },

  documentKnowledge(documentId: string) {
    return get<DocumentKnowledge>(`${BASE}/documents/${documentId}`)
  },

  extractionCandidates(params: {
    document_id?: string
    status?: string
    candidate_type?: string
    entity_type?: string
    keyword?: string
    min_confidence?: number
    limit?: number
  } = {}) {
    return get<ExtractionCandidate[]>(`${BASE}/extraction-candidates`, params)
  },

  reviewExtractionCandidate(id: string, data: { status: 'accepted' | 'rejected' | 'pending' }) {
    return post<ExtractionCandidate>(`${BASE}/extraction-candidates/${id}/review`, data)
  },

  batchReviewExtractionCandidates(data: { ids: string[]; status: 'accepted' | 'rejected' | 'pending' }) {
    return post<ExtractionCandidate[]>(`${BASE}/extraction-candidates/batch-review`, data)
  },

  recommend(data: RecommendationRequest) {
    return post<RecommendationResponse>(`${BASE}/recommendations`, data)
  },

  recommendTools(data: ToolRecommendationRequest) {
    return post<ToolRecommendationResponse>(`${RECOMMENDATION_BASE}/tools`, data)
  },

  solutionReport(data: SolutionReportRequest) {
    return post<SolutionReportResponse>(`${BASE}/solution-report`, data)
  },

  async solutionReportStream(
    data: SolutionReportRequest,
    handlers: SolutionReportStreamHandlers = {},
  ) {
    const response = await fetch(`${API_BASE_URL}${BASE}/solution-report/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })

    if (!response.ok || !response.body) {
      throw new Error(`流式生成请求失败：${response.status}`)
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    const handleLine = (line: string) => {
      const value = line.trim()
      if (!value) return
      const event = JSON.parse(value) as SolutionReportStreamEvent
      if (event.type === 'error') {
        throw new Error(event.message || '流式生成失败')
      }
      if (event.type === 'status') handlers.onStatus?.(event)
      if (event.type === 'meta') handlers.onMeta?.(event)
      if (event.type === 'chunk') handlers.onChunk?.(event)
      if (event.type === 'done') handlers.onDone?.(event)
    }

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''
      lines.forEach(handleLine)
    }

    buffer += decoder.decode()
    handleLine(buffer)
  },
}
