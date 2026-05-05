import { del, get, post, put, upload } from './request'
import type {
  ApiResponse,
  DocumentDetail,
  DocumentItem,
  DocumentListQuery,
  DocumentMetadataPreview,
  DocumentStats,
  DocumentUpdate,
  DocumentUploadParams,
  DocumentUploadResponse,
  MetadataQualityItem,
  MetadataQualityQuery,
  MetadataQualitySummary,
  PageResult,
  ParsingTask,
} from '@/types/document'

const BASE = '/api/v1/documents'

export const documentApi = {
  upload(params: DocumentUploadParams, onProgress?: (percent: number) => void) {
    const form = new FormData()
    form.append('file', params.file)
    if (params.title) form.append('title', params.title)
    if (params.document_type) form.append('document_type', params.document_type)
    if (params.language) form.append('language', params.language)
    if (params.authors) form.append('authors', params.authors)
    if (params.institutions) form.append('institutions', params.institutions)
    if (params.keywords) form.append('keywords', params.keywords)
    if (params.source) form.append('source', params.source)
    if (params.description) form.append('description', params.description)
    return upload<DocumentUploadResponse>(`${BASE}/upload`, form, onProgress)
  },

  previewMetadata(file: File) {
    const form = new FormData()
    form.append('file', file)
    return upload<DocumentMetadataPreview>(`${BASE}/metadata-preview`, form)
  },

  list(query: DocumentListQuery = {}) {
    const params: Record<string, unknown> = {}
    if (query.page) params.page = query.page
    if (query.page_size) params.page_size = query.page_size
    if (query.keyword) params.keyword = query.keyword
    if (query.document_type) params.document_type = query.document_type
    if (query.language) params.language = query.language
    if (query.status) params.status = query.status
    if (query.sort_by) params.sort_by = query.sort_by
    if (query.sort_order) params.sort_order = query.sort_order
    return get<PageResult<DocumentItem>>(BASE, params)
  },

  detail(id: string) {
    return get<DocumentDetail>(`${BASE}/${id}`)
  },

  update(id: string, data: DocumentUpdate) {
    return put<DocumentItem>(`${BASE}/${id}`, data)
  },

  remove(id: string) {
    return del<null>(`${BASE}/${id}`)
  },

  previewUrl(id: string) {
    return get<{ url: string }>(`${BASE}/${id}/preview-url`)
  },

  parsingTasks(id: string) {
    return get<ParsingTask[]>(`${BASE}/${id}/parsing-tasks`)
  },

  parse(id: string) {
    return post<ParsingTask>(`/api/v1/documents/${id}/parse`)
  },

  stats() {
    return get<DocumentStats>(`${BASE}/stats`)
  },

  metadataQuality(query: MetadataQualityQuery = {}) {
    const params: Record<string, unknown> = {}
    if (query.page) params.page = query.page
    if (query.page_size) params.page_size = query.page_size
    if (query.severity) params.severity = query.severity
    if (query.field) params.field = query.field
    if (query.keyword) params.keyword = query.keyword
    if (query.include_clean) params.include_clean = query.include_clean
    return get<PageResult<MetadataQualityItem>>(`${BASE}/metadata-quality`, params)
  },

  metadataQualitySummary() {
    return get<MetadataQualitySummary>(`${BASE}/metadata-quality/summary`)
  },
}
