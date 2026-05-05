export type DocumentStatus =
  | 'uploaded'
  | 'parsing'
  | 'parsed'
  | 'parse_failed'
  | 'chunking'
  | 'chunked'
  | 'embedding'
  | 'embedded'
  | 'extracting'
  | 'extracted'
  | 'graph_ready'

export type DocumentType =
  | 'paper'
  | 'project_report'
  | 'course_material'
  | 'tool_doc'
  | 'book_chapter'
  | 'case_study'
  | 'other'

export type Language = 'zh' | 'en' | 'mixed' | 'unknown'

export type ParsingTaskStatus = 'pending' | 'running' | 'success' | 'failed' | 'cancelled'

export type TaskType =
  | 'parse_text'
  | 'extract_metadata'
  | 'chunking'
  | 'embedding'
  | 'knowledge_extraction'

export interface FileObject {
  id: string
  bucket: string
  object_name: string
  original_filename: string
  content_type: string | null
  file_size: number | null
  etag: string | null
  content_hash: string | null
  extension: string | null
  storage_status: string
  created_at: string
  updated_at: string
}

export interface ParsingTask {
  id: string
  document_id: string
  task_type: TaskType
  status: ParsingTaskStatus
  progress: number
  message: string | null
  result: Record<string, unknown> | null
  error_message: string | null
  started_at: string | null
  finished_at: string | null
  created_at: string
  updated_at: string
}

export interface DocumentItem {
  id: string
  title: string
  original_filename: string
  normalized_filename: string | null
  document_type: DocumentType
  language: Language
  authors: string[]
  institutions: string[]
  keywords: string[]
  publication_year: number | null
  source: string | null
  abstract: string | null
  description: string | null
  status: DocumentStatus
  file_id: string | null
  content_hash: string | null
  created_at: string
  updated_at: string
  deleted_at: string | null
}

export interface DocumentDetail extends DocumentItem {
  file_object: FileObject | null
  parsing_tasks: ParsingTask[]
}

export interface PageResult<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

export interface ApiResponse<T> {
  code: number
  message: string
  data: T
}

export interface DocumentUploadParams {
  file: File
  title?: string
  document_type?: DocumentType
  language?: Language
  authors?: string
  institutions?: string
  keywords?: string
  source?: string
  description?: string
}

export interface DocumentMetadataPreview {
  title: string | null
  document_type: DocumentType
  language: Language
  authors: string[]
  institutions: string[]
  keywords: string[]
  source: string | null
  description: string | null
  confidence: 'low' | 'medium' | 'high' | string
  warnings: string[]
}

export interface DocumentUploadResponse {
  document: DocumentItem
  duplicated: boolean
  message: string
}

export interface DocumentListQuery {
  page?: number
  page_size?: number
  keyword?: string
  document_type?: DocumentType | ''
  language?: Language | ''
  status?: DocumentStatus | ''
  sort_by?: string
  sort_order?: 'asc' | 'desc'
}

export interface DocumentStats {
  total: number
  paper: number
  project_report: number
  pending_parse: number
  parsed: number
  file_count: number
}

export type MetadataQualitySeverity = 'high' | 'medium' | 'low' | 'clean'

export interface MetadataQualityIssue {
  field: string
  severity: MetadataQualitySeverity
  message: string
  current_value: unknown
  suggested_value: unknown
  can_auto_fix: boolean
}

export interface MetadataQualityItem {
  document: DocumentItem
  issue_count: number
  max_severity: MetadataQualitySeverity
  score: number
  issues: MetadataQualityIssue[]
}

export interface MetadataQualitySummary {
  total_documents: number
  issue_documents: number
  clean_documents: number
  high: number
  medium: number
  low: number
  by_field: Record<string, number>
}

export interface MetadataQualityQuery {
  page?: number
  page_size?: number
  severity?: MetadataQualitySeverity | ''
  field?: string
  keyword?: string
  include_clean?: boolean
}

export interface DocumentUpdate {
  title?: string
  document_type?: DocumentType
  language?: Language
  authors?: string[]
  institutions?: string[]
  keywords?: string[]
  publication_year?: number | null
  source?: string | null
  abstract?: string | null
  description?: string | null
  status?: DocumentStatus
}
