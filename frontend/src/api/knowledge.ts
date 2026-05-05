import { get, post } from './request'
import type {
  DocumentKnowledge,
  KnowledgeEntity,
  KnowledgeRelation,
  OnlineCase,
  RecommendationRequest,
  RecommendationResponse,
  SolutionReportRequest,
  SolutionReportResponse,
} from '@/types/knowledge'

const BASE = '/api/v1/knowledge'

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

  recommend(data: RecommendationRequest) {
    return post<RecommendationResponse>(`${BASE}/recommendations`, data)
  },

  solutionReport(data: SolutionReportRequest) {
    return post<SolutionReportResponse>(`${BASE}/solution-report`, data)
  },
}
