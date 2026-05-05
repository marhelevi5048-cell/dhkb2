<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Button, Card, Progress, Space, Table, Tag } from 'ant-design-vue'
import { ReloadOutlined } from '@ant-design/icons-vue'
import StatusTag from '@/components/StatusTag.vue'
import { documentApi } from '@/api/document'
import type { DocumentItem, ParsingTask } from '@/types/document'
import { TASK_TYPE_LABELS } from '@/utils/labels'

interface TaskRow extends ParsingTask {
  document_title?: string
}

const router = useRouter()
const loading = ref(false)
const tasks = ref<TaskRow[]>([])

const fetchTasks = async () => {
  loading.value = true
  try {
    const res = await documentApi.list({ page: 1, page_size: 100, sort_by: 'created_at', sort_order: 'desc' })
    const docs = res.data.items
    const rows: TaskRow[] = []
    await Promise.all(
      docs.map(async (doc: DocumentItem) => {
        try {
          const tr = await documentApi.parsingTasks(doc.id)
          tr.data.forEach((t: ParsingTask) => rows.push({ ...t, document_title: doc.title }))
        } catch {/* skip */}
      })
    )
    rows.sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
    tasks.value = rows
  } finally {
    loading.value = false
  }
}

const fmt = (d: string | null) => d ? new Date(d).toLocaleString('zh-CN', { hour12: false }) : '-'

const columns = [
  { title: '任务类型', dataIndex: 'task_type', key: 'task_type', width: 130 },
  { title: '所属文献', dataIndex: 'document_title', key: 'document_title', ellipsis: true },
  { title: '状态', dataIndex: 'status', key: 'status', width: 100 },
  { title: '进度', dataIndex: 'progress', key: 'progress', width: 130 },
  { title: '说明', dataIndex: 'message', key: 'message', ellipsis: true },
  { title: '开始时间', dataIndex: 'started_at', key: 'started_at', width: 160 },
  { title: '完成时间', dataIndex: 'finished_at', key: 'finished_at', width: 160 },
  { title: '错误信息', dataIndex: 'error_message', key: 'error_message', ellipsis: true },
  { title: '操作', key: 'action', width: 100 },
]

onMounted(fetchTasks)
</script>

<template>
  <div>
    <Card
      title="解析任务"
      :bordered="false"
    >
      <template #extra>
        <Button @click="fetchTasks"><ReloadOutlined /> 刷新</Button>
      </template>
      <Table
        :data-source="tasks"
        :columns="columns"
        :loading="loading"
        row-key="id"
        size="small"
        :scroll="{ x: 1100 }"
        :pagination="{ pageSize: 20, showSizeChanger: true }"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'task_type'">
            {{ TASK_TYPE_LABELS[record.task_type] || record.task_type }}
          </template>
          <template v-else-if="column.key === 'document_title'">
            <a @click="router.push(`/documents/${record.document_id}`)">{{ record.document_title }}</a>
          </template>
          <template v-else-if="column.key === 'status'">
            <StatusTag :status="record.status" type="task" />
          </template>
          <template v-else-if="column.key === 'progress'">
            <Progress :percent="record.progress" size="small" />
          </template>
          <template v-else-if="column.key === 'started_at'">{{ fmt(record.started_at) }}</template>
          <template v-else-if="column.key === 'finished_at'">{{ fmt(record.finished_at) }}</template>
          <template v-else-if="column.key === 'action'">
            <Button type="link" size="small" @click="router.push(`/documents/${record.document_id}`)">查看文献</Button>
          </template>
        </template>
      </Table>
    </Card>
  </div>
</template>
