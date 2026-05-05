<script setup lang="ts">
import { computed } from 'vue'
import { Tag } from 'ant-design-vue'
import type { DocumentStatus, ParsingTaskStatus } from '@/types/document'

const props = defineProps<{
  status: DocumentStatus | ParsingTaskStatus | string
  type?: 'document' | 'task'
}>()

const DOC_STATUS_MAP: Record<string, { color: string; label: string }> = {
  uploaded:     { color: 'default', label: '已上传' },
  parsing:      { color: 'processing', label: '解析中' },
  parsed:       { color: 'success', label: '已解析' },
  parse_failed: { color: 'error', label: '解析失败' },
  chunking:     { color: 'processing', label: '切片中' },
  chunked:      { color: 'cyan', label: '已切片' },
  embedding:    { color: 'processing', label: '向量化中' },
  embedded:     { color: 'blue', label: '已向量化' },
  extracting:   { color: 'processing', label: '抽取中' },
  extracted:    { color: 'geekblue', label: '已抽取' },
  graph_ready:  { color: 'purple', label: '图谱就绪' },
}

const TASK_STATUS_MAP: Record<string, { color: string; label: string }> = {
  pending:   { color: 'default', label: '等待中' },
  running:   { color: 'processing', label: '运行中' },
  success:   { color: 'success', label: '成功' },
  failed:    { color: 'error', label: '失败' },
  cancelled: { color: 'warning', label: '已取消' },
}

const info = computed(() => {
  const map = props.type === 'task' ? TASK_STATUS_MAP : DOC_STATUS_MAP
  return map[props.status] ?? { color: 'default', label: props.status }
})
</script>

<template>
  <Tag :color="info.color">{{ info.label }}</Tag>
</template>
