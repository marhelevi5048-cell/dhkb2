import { defineStore } from 'pinia'
import { ref } from 'vue'
import { documentApi } from '@/api/document'
import type { DocumentItem, DocumentListQuery, DocumentStats, PageResult } from '@/types/document'

export const useDocumentStore = defineStore('document', () => {
  const list = ref<DocumentItem[]>([])
  const total = ref(0)
  const currentPage = ref(1)
  const pageSize = ref(20)
  const loading = ref(false)
  const stats = ref<DocumentStats | null>(null)

  async function fetchList(query: DocumentListQuery = {}) {
    loading.value = true
    try {
      const res = await documentApi.list({
        page: currentPage.value,
        page_size: pageSize.value,
        ...query,
      })
      list.value = res.data.items
      total.value = res.data.total
    } finally {
      loading.value = false
    }
  }

  async function fetchStats() {
    try {
      const res = await documentApi.stats()
      stats.value = res.data
    } catch {
      // stats 加载失败不影响主流程
    }
  }

  return { list, total, currentPage, pageSize, loading, stats, fetchList, fetchStats }
})
