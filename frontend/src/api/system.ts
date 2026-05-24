import { get, post, put } from './request'

const BASE = '/api/v1/system'

export interface LlmConfig {
  provider: string
  enabled: boolean
  configured: boolean
  masked_api_key: string | null
  base_url: string | null
  model: string | null
  temperature: number
  max_tokens: number
  thinking: string | null
  reasoning_effort: string | null
}

export interface LlmConfigPayload {
  provider: string
  api_key?: string
  base_url: string
  model: string
  temperature: number
  max_tokens: number
  thinking?: string
  reasoning_effort?: string
}

export interface LlmConnectionTestResult {
  ok: boolean
  message: string
  provider: string
  model: string | null
}

export const systemApi = {
  llmConfig() {
    return get<LlmConfig>(`${BASE}/llm-config`)
  },

  saveLlmConfig(data: LlmConfigPayload) {
    return put<LlmConfig>(`${BASE}/llm-config`, data)
  },

  testLlmConfig(data: LlmConfigPayload) {
    return post<LlmConnectionTestResult>(`${BASE}/llm-config/test`, data)
  },
}
